/* Moteur de recherche hybride : exacte par le sens, BM25 par les mots, fusion RRF, et Qdrant pour passer à l'échelle. */
#define _POSIX_C_SOURCE 200809L
#include <cjson/cJSON.h>
#include <curl/curl.h>
#include <inttypes.h>
#include <math.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define K1 1.2
#define B 0.75
#define RRF 60
#define PROFONDEUR 20
#define LOT 64

/* Une erreur est une chaîne annoncée au client ; NULL veut dire que tout va bien. */
typedef const char *erreur;

/* « Le mot est présent n fois dans ce fragment. » Le tableau trié de ces lignes est l'index inversé. */
struct presence {
    char *mot;
    int fragment, n;
};

struct note {
    int fragment;
    double score;
    const char *id;
};

struct moteur {
    int nombre, dimension;
    cJSON **fragments;
    double *vecteurs, *normes;
    struct presence *index;
    size_t presences;
};

static void *reserver(size_t nombre, size_t taille)
{
    void *zone = calloc(nombre ? nombre : 1, taille);
    if (!zone) {
        fputs("Erreur : mémoire épuisée\n", stderr);
        exit(1);
    }
    return zone;
}

static const char *champ(const cJSON *objet, const char *nom)
{
    const char *texte = cJSON_GetStringValue(cJSON_GetObjectItemCaseSensitive(objet, nom));
    return texte ? texte : "";
}

/* --- Découper en mots --- */

/* Écrit dans « sortie » la lettre nue et rend le nombre d'octets lus. Suffit aux lettres françaises, en UTF-8. */
static size_t lettre(const unsigned char *c, char sortie[3])
{
    static const char LATIN[] = "aaaaaa*ceeeeiiii-nooooo--uuuuy--"; /* De U+00C0 à U+00DF, puis de U+00E0 à U+00FF. */
    memset(sortie, 0, 3);
    if (*c < 0x80) {
        bool majuscule = *c >= 'A' && *c <= 'Z';
        sortie[0] = majuscule ? (char)(*c + 32) : (*c >= 'a' && *c <= 'z') || (*c >= '0' && *c <= '9') ? (char)*c : ' ';
        return 1;
    }
    if (c[0] == 0xC3 && c[1] >= 0x80) {
        char l = c[1] == 0xBF ? 'y' : LATIN[c[1] & 0x1F];
        strcpy(sortie, l == '*' ? "ae" : (char[]){l == '-' ? ' ' : l, 0});
        return 2;
    }
    if (c[0] == 0xC5 && (c[1] == 0x92 || c[1] == 0x93)) {
        strcpy(sortie, "oe");
        return 2;
    }
    if ((c[0] == 0xCC && c[1] >= 0x80) || (c[0] == 0xCD && c[1] >= 0x80 && c[1] <= 0xAF))
        return 2; /* Accent écrit à part : on le retire sans couper le mot. */
    size_t lus = 1;
    while ((c[lus] & 0xC0) == 0x80)
        lus++;
    sortie[0] = ' ';
    return lus;
}

/* Rend le texte aplati : des mots séparés par des espaces. À libérer par l'appelant. */
static char *aplatir(const char *texte)
{
    char *plat = reserver(strlen(texte) * 2 + 1, 1), *fin = plat, l[3];
    for (const unsigned char *c = (const unsigned char *)texte; *c;) {
        c += lettre(c, l);
        fin = stpcpy(fin, l);
    }
    return plat;
}

/* --- Charger et indexer --- */

static bool normaliser(double *v, int dimension)
{
    double somme = 0;
    for (int i = 0; i < dimension; i++)
        somme += v[i] * v[i];
    double longueur = sqrt(somme);
    if (longueur == 0 || !isfinite(longueur))
        return false;
    for (int i = 0; i < dimension; i++)
        v[i] /= longueur;
    return true;
}

static int comparer_presences(const void *a, const void *b)
{
    const struct presence *x = a, *y = b;
    int ordre = strcmp(x->mot, y->mot);
    return ordre ? ordre : x->fragment - y->fragment;
}

static FILE *ouvrir(const char *dossier, const char *nom)
{
    char chemin[4096];
    snprintf(chemin, sizeof chemin, "%s/%s", dossier, nom);
    FILE *f = fopen(chemin, "rb");
    if (!f) {
        fprintf(stderr, "Erreur : %s illisible\n", chemin);
        exit(1);
    }
    return f;
}

static void indexer_mots(struct moteur *m)
{
    double *tailles = reserver((size_t)m->nombre, sizeof *tailles), total = 0;
    size_t capacite = 0, n = 0;
    for (int i = 0; i < m->nombre; i++) {
        const char *parties[] = {champ(m->fragments[i], "titre"), champ(m->fragments[i], "texte")};
        for (int p = 0; p < 2; p++) {
            char *plat = aplatir(parties[p]), *suite = NULL;
            for (char *mot = strtok_r(plat, " ", &suite); mot; mot = strtok_r(NULL, " ", &suite)) {
                if (n == capacite) {
                    capacite = capacite ? capacite * 2 : 1024;
                    struct presence *plus = realloc(m->index, capacite * sizeof *plus);
                    if (!plus)
                        exit(1);
                    m->index = plus;
                }
                m->index[n++] = (struct presence){strdup(mot), i, 1};
                tailles[i]++;
                total++;
            }
            free(plat);
        }
    }
    qsort(m->index, n, sizeof *m->index, comparer_presences);
    size_t garde = 0; /* Les lignes identiques se suivent : on les fusionne en comptant. */
    for (size_t i = 0; i < n; i++) {
        if (garde && comparer_presences(&m->index[garde - 1], &m->index[i]) == 0) {
            m->index[garde - 1].n++;
            free(m->index[i].mot);
        } else {
            m->index[garde++] = m->index[i];
        }
    }
    m->presences = garde;
    m->normes = reserver((size_t)m->nombre, sizeof *m->normes);
    for (int i = 0; i < m->nombre; i++)
        m->normes[i] = K1 * (1 - B + B * tailles[i] / (total / m->nombre));
    free(tailles);
}

static void charger(struct moteur *m, const char *dossier)
{
    FILE *f = ouvrir(dossier, "corpus.jsonl");
    char *ligne = NULL;
    size_t capacite = 0;
    while (getline(&ligne, &capacite, f) > 0) {
        cJSON **plus = realloc(m->fragments, (size_t)(m->nombre + 1) * sizeof *plus);
        if (!plus)
            exit(1);
        m->fragments = plus;
        if (!(m->fragments[m->nombre++] = cJSON_Parse(ligne))) {
            fputs("Erreur : corpus illisible\n", stderr);
            exit(1);
        }
    }
    free(ligne);
    fclose(f);

    f = ouvrir(dossier, "corpus.f32");
    fseek(f, 0, SEEK_END);
    size_t nombres = (size_t)ftell(f) / 4;
    rewind(f);
    m->dimension = m->nombre ? (int)(nombres / (size_t)m->nombre) : 0;
    m->vecteurs = reserver(nombres, sizeof *m->vecteurs);
    unsigned char o[4];
    for (size_t i = 0; i < nombres && fread(o, 1, 4, f) == 4; i++) {
        /* Octets assemblés un par un : le résultat ne dépend pas du processeur. */
        uint32_t bits = o[0] | (uint32_t)o[1] << 8 | (uint32_t)o[2] << 16 | (uint32_t)o[3] << 24;
        float x;
        memcpy(&x, &bits, sizeof x);
        m->vecteurs[i] = x;
    }
    fclose(f);
    for (int i = 0; i < m->nombre; i++) {
        if (!normaliser(m->vecteurs + (size_t)i * (size_t)m->dimension, m->dimension)) {
            fputs("Erreur : vecteur nul\n", stderr);
            exit(1);
        }
    }
    indexer_mots(m);
}

static void liberer(struct moteur *m)
{
    for (int i = 0; i < m->nombre; i++)
        cJSON_Delete(m->fragments[i]);
    for (size_t i = 0; i < m->presences; i++)
        free(m->index[i].mot);
    free(m->fragments);
    free(m->vecteurs);
    free(m->normes);
    free(m->index);
}

/* --- Les trois recherches --- */

/* « scores » a une case par fragment ; NAN veut dire « absent de la liste ». */
static double *liste_vide(const struct moteur *m)
{
    double *scores = reserver((size_t)m->nombre, sizeof *scores);
    for (int i = 0; i < m->nombre; i++)
        scores[i] = NAN;
    return scores;
}

static void ajouter(double *scores, int i, double points)
{
    scores[i] = isnan(scores[i]) ? points : scores[i] + points;
}

/* À score égal, l'identifiant décide : « qsort » ne garantit aucun ordre entre égaux. */
static int comparer_notes(const void *a, const void *b)
{
    const struct note *x = a, *y = b;
    return x->score != y->score ? (x->score < y->score ? 1 : -1) : strcmp(x->id, y->id);
}

static struct note *classer(const struct moteur *m, const double *scores, int k, int *trouves)
{
    struct note *notes = reserver((size_t)m->nombre, sizeof *notes);
    int n = 0;
    for (int i = 0; i < m->nombre; i++)
        if (!isnan(scores[i]))
            notes[n++] = (struct note){i, scores[i], champ(m->fragments[i], "id")};
    qsort(notes, (size_t)n, sizeof *notes, comparer_notes);
    *trouves = n < k ? n : k;
    return notes;
}

static bool permis(const struct moteur *m, int i, const cJSON *filtre)
{
    const cJSON *condition;
    cJSON_ArrayForEach(condition, filtre)
        if (!cJSON_Compare(condition, cJSON_GetObjectItemCaseSensitive(m->fragments[i], condition->string), true))
            return false;
    return true;
}

static erreur valider(const struct moteur *m, const cJSON *vecteur, double **sortie)
{
    if (!cJSON_IsArray(vecteur) || cJSON_GetArraySize(vecteur) != m->dimension)
        return "vecteur";
    double *v = reserver((size_t)m->dimension, sizeof *v);
    int i = 0;
    const cJSON *x;
    cJSON_ArrayForEach(x, vecteur) v[i++] = cJSON_IsNumber(x) ? x->valuedouble : NAN;
    if (!normaliser(v, m->dimension)) {
        free(v);
        return "vecteur";
    }
    *sortie = v;
    return NULL;
}

static erreur exacte(const struct moteur *m, const cJSON *vecteur, const cJSON *filtre, double *scores)
{
    double *q;
    erreur e = valider(m, vecteur, &q);
    if (e)
        return e;
    for (int i = 0; i < m->nombre; i++) {
        if (!permis(m, i, filtre))
            continue;
        const double *v = m->vecteurs + (size_t)i * (size_t)m->dimension;
        double somme = 0;
        for (int j = 0; j < m->dimension; j++)
            somme += q[j] * v[j];
        scores[i] = somme;
    }
    free(q);
    return NULL;
}

/* Première ligne de l'index dont le mot n'est pas avant celui cherché : une recherche dichotomique. */
static size_t premiere(const struct moteur *m, const char *mot)
{
    size_t bas = 0, haut = m->presences;
    while (bas < haut) {
        size_t milieu = bas + (haut - bas) / 2;
        if (strcmp(m->index[milieu].mot, mot) < 0)
            bas = milieu + 1;
        else
            haut = milieu;
    }
    return bas;
}

static bool deja_vu(char *const *vus, size_t n, const char *mot)
{
    for (size_t i = 0; i < n; i++)
        if (strcmp(vus[i], mot) == 0)
            return true;
    return false;
}

static void bm25(const struct moteur *m, const char *question, const cJSON *filtre, double *scores)
{
    char *plat = aplatir(question), *suite = NULL;
    char **vus = reserver(strlen(plat) / 2 + 1, sizeof *vus);
    size_t nombre_vus = 0;
    for (char *mot = strtok_r(plat, " ", &suite); mot; mot = strtok_r(NULL, " ", &suite)) {
        if (deja_vu(vus, nombre_vus, mot))
            continue;
        vus[nombre_vus++] = mot;
        size_t debut = premiere(m, mot), fin = debut;
        while (fin < m->presences && strcmp(m->index[fin].mot, mot) == 0)
            fin++;
        double presents = (double)(fin - debut), rarete = log(1 + (m->nombre - presents + 0.5) / (presents + 0.5));
        for (size_t p = debut; p < fin; p++) {
            int i = m->index[p].fragment, n = m->index[p].n;
            if (permis(m, i, filtre))
                ajouter(scores, i, rarete * n * (K1 + 1) / (n + m->normes[i]));
        }
    }
    free(vus);
    free(plat);
}

static void ajouter_rangs(const struct moteur *m, const double *liste, double *scores)
{
    int n;
    struct note *notes = classer(m, liste, PROFONDEUR, &n);
    for (int rang = 0; rang < n; rang++)
        ajouter(scores, notes[rang].fragment, 1.0 / (RRF + rang + 1));
    free(notes);
}

static erreur hybride(const struct moteur *m, const char *question, const cJSON *vecteur, const cJSON *filtre, double *scores)
{
    double *sens = liste_vide(m), *mots = liste_vide(m);
    erreur e = exacte(m, vecteur, filtre, sens);
    if (!e) {
        bm25(m, question, filtre, mots);
        ajouter_rangs(m, sens, scores);
        ajouter_rangs(m, mots, scores);
    }
    free(sens);
    free(mots);
    return e;
}

/* --- Qdrant, par son API HTTP --- */

struct recu {
    char *octets;
    size_t longueur;
};

static size_t recevoir(char *donnees, size_t taille, size_t nombre, void *contexte)
{
    struct recu *r = contexte;
    size_t n = taille * nombre;
    char *plus = realloc(r->octets, r->longueur + n + 1);
    if (!plus)
        return 0;
    r->octets = plus;
    memcpy(r->octets + r->longueur, donnees, n);
    r->longueur += n;
    r->octets[r->longueur] = 0;
    return n;
}

static const char *variable(const char *nom, const char *defaut)
{
    const char *valeur = getenv(nom);
    return valeur && *valeur ? valeur : defaut;
}

/* Consomme « corps ». Si « reponse » n'est pas NULL, l'appelant devra la détruire. */
static erreur qdrant(const char *methode, const char *suffixe, cJSON *corps, cJSON **reponse)
{
    char adresse[2048], cle[512];
    snprintf(adresse, sizeof adresse, "%s/collections/%s%s", variable("QDRANT_URL", ""), variable("COLLECTION", "fragments"), suffixe);
    snprintf(cle, sizeof cle, "api-key: %s", variable("QDRANT_API_KEY", ""));
    char *envoi = cJSON_PrintUnformatted(corps);
    cJSON_Delete(corps);
    struct recu recu = {0};
    struct curl_slist *entetes = curl_slist_append(curl_slist_append(NULL, "Content-Type: application/json"), cle);
    CURL *client = curl_easy_init();
    long code = 0;
    curl_easy_setopt(client, CURLOPT_URL, adresse);
    curl_easy_setopt(client, CURLOPT_CUSTOMREQUEST, methode);
    curl_easy_setopt(client, CURLOPT_HTTPHEADER, entetes);
    curl_easy_setopt(client, CURLOPT_POSTFIELDS, envoi);
    curl_easy_setopt(client, CURLOPT_WRITEFUNCTION, recevoir);
    curl_easy_setopt(client, CURLOPT_WRITEDATA, &recu);
    curl_easy_setopt(client, CURLOPT_TIMEOUT, 30L);
    CURLcode retour = curl_easy_perform(client);
    curl_easy_getinfo(client, CURLINFO_RESPONSE_CODE, &code);
    curl_easy_cleanup(client);
    curl_slist_free_all(entetes);
    free(envoi);
    bool existe = code == 409 && strcmp(methode, "PUT") == 0; /* La collection existe déjà. */
    erreur e = retour == CURLE_OK && (code == 200 || existe) ? NULL : "qdrant";
    if (!e && reponse && !(*reponse = cJSON_Parse(recu.octets ? recu.octets : "")))
        e = "qdrant";
    free(recu.octets);
    return e;
}

static uint64_t hacher(const char *texte, uint64_t h)
{
    for (; *texte; texte++)
        h = (h ^ (unsigned char)*texte) * UINT64_C(0x100000001b3);
    return h;
}

/* Qdrant veut un UUID. On le tire de l'identifiant par un hachage FNV-1a : réindexer remplace, sans jamais ajouter. */
static void numero(const char *id, char uuid[37])
{
    uint64_t a = hacher(id, UINT64_C(0xcbf29ce484222325)), b = hacher(id, UINT64_C(0x6c62272e07bb0142));
    snprintf(uuid, 37, "%08" PRIx64 "-%04" PRIx64 "-%04" PRIx64 "-%04" PRIx64 "-%012" PRIx64, a >> 32, (a >> 16) & 0xFFFF, a & 0xFFFF,
             b >> 48, b & UINT64_C(0xFFFFFFFFFFFF));
}

static erreur indexer(const struct moteur *m)
{
    cJSON *corps = cJSON_CreateObject(), *vecteurs = cJSON_AddObjectToObject(corps, "vectors");
    cJSON_AddNumberToObject(vecteurs, "size", m->dimension);
    cJSON_AddStringToObject(vecteurs, "distance", "Cosine");
    erreur e = qdrant("PUT", "", corps, NULL);
    if (e)
        return e;
    /* L'index du filtre avant les points : le graphe en tient alors compte. */
    corps = cJSON_CreateObject();
    cJSON_AddStringToObject(corps, "field_name", "equipe");
    cJSON_AddStringToObject(corps, "field_schema", "keyword");
    e = qdrant("PUT", "/index?wait=true", corps, NULL);
    for (int debut = 0; !e && debut < m->nombre; debut += LOT) {
        corps = cJSON_CreateObject();
        cJSON *points = cJSON_AddArrayToObject(corps, "points");
        for (int i = debut; i < m->nombre && i < debut + LOT; i++) {
            char uuid[37];
            numero(champ(m->fragments[i], "id"), uuid);
            cJSON *point = cJSON_CreateObject();
            cJSON_AddStringToObject(point, "id", uuid);
            cJSON_AddItemToObject(point, "vector", cJSON_CreateDoubleArray(m->vecteurs + (size_t)i * (size_t)m->dimension, m->dimension));
            cJSON_AddItemReferenceToObject(point, "payload", m->fragments[i]);
            cJSON_AddItemToArray(points, point);
        }
        e = qdrant("PUT", "/points?wait=true", corps, NULL);
    }
    return e;
}

static void ajouter_resultat(cJSON *resultats, const char *id, double score)
{
    cJSON *r = cJSON_CreateObject();
    cJSON_AddStringToObject(r, "id", id);
    cJSON_AddNumberToObject(r, "score", score);
    cJSON_AddItemToArray(resultats, r);
}

static erreur chercher_qdrant(const struct moteur *m, const cJSON *requete, int k, cJSON *resultats)
{
    double *q;
    erreur e = valider(m, cJSON_GetObjectItemCaseSensitive(requete, "vecteur"), &q);
    if (e)
        return e;
    cJSON *corps = cJSON_CreateObject(), *reponse = NULL;
    cJSON_AddItemToObject(corps, "query", cJSON_CreateDoubleArray(q, m->dimension));
    free(q);
    cJSON_AddNumberToObject(corps, "limit", k);
    cJSON_AddItemToArray(cJSON_AddArrayToObject(corps, "with_payload"), cJSON_CreateString("id"));
    const cJSON *filtre = cJSON_GetObjectItemCaseSensitive(requete, "filtre"), *condition;
    const cJSON *ef = cJSON_GetObjectItemCaseSensitive(requete, "ef");
    if (cJSON_GetArraySize(filtre)) {
        cJSON *conditions = cJSON_AddArrayToObject(cJSON_AddObjectToObject(corps, "filter"), "must");
        cJSON_ArrayForEach(condition, filtre)
        {
            cJSON *c = cJSON_CreateObject();
            cJSON_AddStringToObject(c, "key", condition->string);
            cJSON_AddItemToObject(cJSON_AddObjectToObject(c, "match"), "value", cJSON_Duplicate(condition, true));
            cJSON_AddItemToArray(conditions, c);
        }
    }
    if (ef)
        cJSON_AddItemToObject(cJSON_AddObjectToObject(corps, "params"), "hnsw_ef", cJSON_Duplicate(ef, true));
    e = qdrant("POST", "/points/query", corps, &reponse);
    const cJSON *points = cJSON_GetObjectItemCaseSensitive(cJSON_GetObjectItemCaseSensitive(reponse, "result"), "points"), *p;
    if (!e && !cJSON_IsArray(points))
        e = "qdrant";
    if (!e)
        cJSON_ArrayForEach(p, points) ajouter_resultat(resultats, champ(cJSON_GetObjectItemCaseSensitive(p, "payload"), "id"),
                                                       cJSON_GetNumberValue(cJSON_GetObjectItemCaseSensitive(p, "score")));
    cJSON_Delete(reponse);
    return e;
}

/* --- Une requête par ligne --- */

static erreur repondre(const struct moteur *m, const cJSON *requete, cJSON *resultats)
{
    if (!cJSON_IsObject(requete))
        return "json";
    const char *mode = champ(requete, "mode"), *question = champ(requete, "question");
    const cJSON *kj = cJSON_GetObjectItemCaseSensitive(requete, "k"), *filtre = cJSON_GetObjectItemCaseSensitive(requete, "filtre");
    const cJSON *vecteur = cJSON_GetObjectItemCaseSensitive(requete, "vecteur");
    bool par_mots = strcmp(mode, "bm25") == 0, les_deux = strcmp(mode, "hybride") == 0, distante = strcmp(mode, "qdrant") == 0;
    if (!par_mots && !les_deux && !distante && strcmp(mode, "exacte") != 0)
        return "mode";
    double k = kj ? cJSON_GetNumberValue(kj) : 5;
    if (!(k >= 1 && k <= 100) || k != floor(k)) /* Écrit ainsi, le test refuse aussi NAN. */
        return "k";
    if ((par_mots || les_deux) && !cJSON_IsString(cJSON_GetObjectItemCaseSensitive(requete, "question")))
        return "question";
    if (distante)
        return chercher_qdrant(m, requete, (int)k, resultats);
    double *scores = liste_vide(m);
    erreur e = NULL;
    if (par_mots)
        bm25(m, question, filtre, scores);
    else
        e = les_deux ? hybride(m, question, vecteur, filtre, scores) : exacte(m, vecteur, filtre, scores);
    if (!e) {
        int n;
        struct note *notes = classer(m, scores, (int)k, &n);
        for (int i = 0; i < n; i++)
            ajouter_resultat(resultats, notes[i].id, notes[i].score);
        free(notes);
    }
    free(scores);
    return e;
}

static void afficher(cJSON *reponse)
{
    char *texte = cJSON_PrintUnformatted(reponse);
    puts(texte);
    fflush(stdout);
    free(texte);
    cJSON_Delete(reponse);
}

int main(int nombre, char **arguments)
{
    if (nombre < 2 || nombre > 3 || (nombre == 3 && strcmp(arguments[2], "indexer") != 0)) {
        fputs("Usage : recherche DOSSIER [indexer]\n", stderr);
        return 1;
    }
    curl_global_init(CURL_GLOBAL_DEFAULT);
    struct moteur m = {0};
    charger(&m, arguments[1]);
    erreur e = NULL;
    if (nombre == 3) {
        if ((e = indexer(&m)))
            fprintf(stderr, "Erreur : %s\n", e);
        else
            printf("{\"indexes\":%d}\n", m.nombre);
    } else {
        char *ligne = NULL;
        size_t capacite = 0;
        while (getline(&ligne, &capacite, stdin) > 0) {
            cJSON *requete = cJSON_Parse(ligne), *resultats = cJSON_CreateArray(), *reponse = cJSON_CreateObject();
            erreur refus = repondre(&m, requete, resultats);
            if (refus) {
                cJSON_AddStringToObject(reponse, "erreur", refus);
                cJSON_Delete(resultats);
            } else {
                cJSON_AddItemToObject(reponse, "resultats", resultats);
            }
            afficher(reponse);
            cJSON_Delete(requete);
        }
        free(ligne);
    }
    liberer(&m);
    curl_global_cleanup();
    return e ? 1 : 0;
}
