/* Banc d'essai de prompts : évaluer une version sur des cas, comparer deux versions, décider. */
#define _GNU_SOURCE
#include <cjson/cJSON.h>
#include <ctype.h>
#include <curl/curl.h>
#include <math.h>
#include <openssl/evp.h>
#include <pthread.h>
#include <stdarg.h>
#include <stdatomic.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

enum { FINI = 0, INCOMPLET = 1, USAGE = 2, REFUSER = 3, INDECIS = 4 };

static const char *const FICHIERS[] = {"consigne.md", "exemples.jsonl", "etiquettes.txt"};

/* Seul le fil principal appelle cette fonction : les autres notent leur échec et s'arrêtent. */
__attribute__((format(printf, 2, 3))) static _Noreturn void arreter(int code, const char *format, ...)
{
    va_list valeurs;
    va_start(valeurs, format);
    fputs("erreur : ", stderr);
    vfprintf(stderr, format, valeurs);
    fputc('\n', stderr);
    va_end(valeurs);
    exit(code);
}

static const char *reglage(const char *nom, const char *defaut)
{
    const char *valeur = getenv(nom);
    return valeur && *valeur ? valeur : defaut;
}

/* ---- Textes ---- */

struct texte {
    char *octets;
    size_t longueur;
};

static void ajouter(struct texte *t, const char *octets, size_t longueur)
{
    char *plus = realloc(t->octets, t->longueur + longueur + 1);
    if (!plus)
        arreter(INCOMPLET, "mémoire insuffisante");
    t->octets = plus;
    memcpy(t->octets + t->longueur, octets, longueur);
    t->longueur += longueur;
    t->octets[t->longueur] = '\0';
}

static void coller(struct texte *t, const char *chaine)
{
    ajouter(t, chaine, strlen(chaine));
}

/* octets vaut NULL si le fichier n'existe pas. */
static struct texte lire(const char *dossier, const char *nom)
{
    char chemin[4096], bloc[8192];
    snprintf(chemin, sizeof chemin, "%s%s%s", dossier, *dossier ? "/" : "", nom);
    struct texte t = {0};
    FILE *f = fopen(chemin, "rb");
    if (!f)
        return t;
    ajouter(&t, "", 0);
    for (size_t n; (n = fread(bloc, 1, sizeof bloc, f)) > 0;)
        ajouter(&t, bloc, n);
    fclose(f);
    return t;
}

static struct texte lire_ou_arreter(const char *dossier, const char *nom)
{
    struct texte t = lire(dossier, nom);
    if (!t.octets)
        arreter(USAGE, "fichier illisible : %s", nom);
    return t;
}

static const char *champ(const cJSON *objet, const char *nom)
{
    const char *valeur = cJSON_GetStringValue(cJSON_GetObjectItemCaseSensitive(objet, nom));
    if (!valeur)
        arreter(USAGE, "champ absent : %s", nom);
    return valeur;
}

/* Un tableau JSON, à partir d'un fichier d'un objet par ligne. */
static cJSON *lire_jsonl(char *contenu)
{
    cJSON *liste = cJSON_CreateArray();
    char *reste = contenu;
    for (char *ligne; (ligne = strsep(&reste, "\n"));) {
        if (!ligne[strspn(ligne, " \t\r")])
            continue;
        cJSON *objet = cJSON_Parse(ligne);
        if (!objet)
            arreter(USAGE, "ligne JSON invalide");
        cJSON_AddItemToArray(liste, objet);
    }
    return liste;
}

/* ---- Prompt : une version est un dossier ---- */

struct prompt {
    char empreinte[13];
    struct texte consigne, etiquettes; /* Étiquettes : « acces, reseau, securite ». */
    cJSON *exemples;
};

/* L'empreinte change dès qu'un octet change. */
static void calculer_empreinte(const char *dossier, char *hexa)
{
    unsigned char resume[EVP_MAX_MD_SIZE];
    EVP_MD_CTX *hache = EVP_MD_CTX_new();
    EVP_DigestInit_ex(hache, EVP_sha256(), NULL);
    for (size_t i = 0; i < sizeof FICHIERS / sizeof *FICHIERS; i++) {
        struct texte t = lire(dossier, FICHIERS[i]);
        char entete[64];
        if (t.octets) {
            EVP_DigestUpdate(hache, entete, (size_t)snprintf(entete, sizeof entete, "%s\n%zu\n", FICHIERS[i], t.longueur));
            EVP_DigestUpdate(hache, t.octets, t.longueur);
        }
        free(t.octets);
    }
    EVP_DigestFinal_ex(hache, resume, NULL);
    EVP_MD_CTX_free(hache);
    for (int i = 0; i < 6; i++)
        sprintf(hexa + 2 * i, "%02x", resume[i]);
}

/* Remplace {{nom}}. Une variable inconnue est une erreur, jamais un trou dans la consigne. */
static struct texte remplir(const char *modele, const char *etiquettes)
{
    struct texte t = {0};
    modele += strspn(modele, " \t\r\n");
    coller(&t, "");
    while (*modele) {
        size_t n = 0;
        if (!strncmp(modele, "{{", 2))
            while (isalnum((unsigned char)modele[2 + n]) || modele[2 + n] == '_')
                n++;
        if (n && !strncmp(modele + 2 + n, "}}", 2)) {
            if (n != strlen("etiquettes") || strncmp(modele + 2, "etiquettes", n))
                arreter(USAGE, "variable inconnue dans la consigne : %.*s", (int)n, modele + 2);
            coller(&t, etiquettes);
            modele += n + 4;
        } else {
            ajouter(&t, modele++, 1);
        }
    }
    while (t.longueur && strchr(" \t\r\n", t.octets[t.longueur - 1]))
        t.octets[--t.longueur] = '\0';
    return t;
}

static struct prompt charger(const char *dossier)
{
    struct prompt p = {0};
    calculer_empreinte(dossier, p.empreinte);
    struct texte liste = lire_ou_arreter(dossier, "etiquettes.txt"), consigne = lire_ou_arreter(dossier, "consigne.md"), exemples = lire(dossier, "exemples.jsonl");
    char *memoire;
    coller(&p.etiquettes, "");
    for (char *mot = strtok_r(liste.octets, " \t\r\n", &memoire); mot; mot = strtok_r(NULL, " \t\r\n", &memoire)) {
        if (p.etiquettes.longueur)
            coller(&p.etiquettes, ", ");
        coller(&p.etiquettes, mot);
    }
    p.consigne = remplir(consigne.octets, p.etiquettes.octets);
    p.exemples = exemples.octets ? lire_jsonl(exemples.octets) : cJSON_CreateArray();
    const cJSON *e;
    cJSON_ArrayForEach(e, p.exemples)
    {
        champ(e, "entree"); /* Contrôlé ici, avant de lancer le moindre fil. */
        champ(e, "attendu");
    }
    free(liste.octets);
    free(consigne.octets);
    free(exemples.octets);
    return p;
}

/* Entoure les données de balises qu'elles ne peuvent pas refermer elles-mêmes. */
static void encadrer(cJSON *messages, const char *donnees)
{
    struct texte t = {0};
    coller(&t, "<message>\n");
    for (; *donnees; donnees++) {
        if (!strncasecmp(donnees, "<message>", 9) || !strncasecmp(donnees, "</message>", 10))
            coller(&t, "&lt;");
        else
            ajouter(&t, donnees, 1);
    }
    coller(&t, "\n</message>");
    cJSON *m = cJSON_CreateObject();
    cJSON_AddStringToObject(m, "role", "user");
    cJSON_AddStringToObject(m, "content", t.octets);
    cJSON_AddItemToArray(messages, m);
    free(t.octets);
}

static char *corps_json(const struct prompt *p, const char *entree)
{
    cJSON *corps = cJSON_CreateObject(), *m = cJSON_CreateObject();
    cJSON_AddStringToObject(corps, "model", reglage("LLM_MODEL", "faux-llm-1"));
    cJSON_AddNumberToObject(corps, "temperature", 0);
    cJSON_AddNumberToObject(corps, "max_completion_tokens", 16);
    cJSON *messages = cJSON_AddArrayToObject(corps, "messages");
    cJSON_AddStringToObject(m, "role", "system");
    cJSON_AddStringToObject(m, "content", p->consigne.octets);
    cJSON_AddItemToArray(messages, m);
    const cJSON *e;
    cJSON_ArrayForEach(e, p->exemples)
    {
        encadrer(messages, champ(e, "entree"));
        m = cJSON_CreateObject();
        cJSON_AddStringToObject(m, "role", "assistant");
        cJSON_AddStringToObject(m, "content", champ(e, "attendu"));
        cJSON_AddItemToArray(messages, m);
    }
    encadrer(messages, entree);
    char *texte = cJSON_PrintUnformatted(corps);
    cJSON_Delete(corps);
    return texte;
}

/* Ramène la réponse à une étiquette connue. Aucune devinette : une phrase est hors format, et la fonction rend faux. */
static bool interpreter(const struct prompt *p, const char *texte, char *mot, size_t taille)
{
    /* Une lettre accentuée occupe deux octets : on compare des morceaux, pas des caractères. '\0' : signe à retirer aux bords. */
    static const struct { const char *de; char vers; } REGLES[] = {
        {"é", 'e'}, {"è", 'e'}, {"ê", 'e'}, {"É", 'e'}, {"È", 'e'}, {"Ê", 'e'}, {"à", 'a'}, {"À", 'a'}, {"ù", 'u'}, {"û", 'u'}, {"Ù", 'u'}, {"Û", 'u'},
        {"ô", 'o'}, {"Ô", 'o'}, {"î", 'i'}, {"Î", 'i'}, {"ç", 'c'}, {"Ç", 'c'}, {" ", 0}, {"\t", 0}, {"\r", 0}, {"\n", 0}, {".", 0}, {"*", 0},
        {"\"", 0}, {"'", 0}, {"`", 0}, {"«", 0}, {"»", 0}, {"\u00a0", 0}, {"\u202f", 0}};
    size_t n = 0;
    bool bord = false; /* Un signe retiré, puis encore une lettre : c'est une phrase. */
    while (*texte) {
        size_t r = 0, regles = sizeof REGLES / sizeof *REGLES;
        while (r < regles && strncmp(texte, REGLES[r].de, strlen(REGLES[r].de)))
            r++;
        char lettre = r < regles ? REGLES[r].vers : (char)tolower((unsigned char)*texte);
        texte += r < regles ? strlen(REGLES[r].de) : 1;
        if (!lettre) {
            bord = n > 0;
            continue;
        }
        if (bord || n + 1 >= taille)
            return false;
        mot[n++] = lettre;
    }
    mot[n] = '\0';
    for (const char *e = p->etiquettes.octets; n && *e;) {
        size_t l = strcspn(e, ",");
        if (l == n && !strncmp(e, mot, n))
            return true;
        e += l + (e[l] ? 2 : 0);
    }
    return false;
}

/* ---- Appels au modèle ---- */

static size_t recevoir(char *octets, size_t unite, size_t nombre, void *contexte)
{
    ajouter(contexte, octets, unite * nombre);
    return unite * nombre;
}

/* Rend le texte de la réponse, à libérer, ou NULL avec la raison dans « raison ». */
static char *appeler(const char *corps, long *jetons, char *raison, size_t taille)
{
    char url[1024], autorisation[1024];
    snprintf(url, sizeof url, "%s/chat/completions", getenv("LLM_BASE_URL"));
    snprintf(autorisation, sizeof autorisation, "Authorization: Bearer %s", reglage("LLM_API_KEY", ""));
    struct curl_slist *entetes = curl_slist_append(NULL, "Content-Type: application/json");
    if (getenv("LLM_API_KEY"))
        entetes = curl_slist_append(entetes, autorisation);
    CURL *client = curl_easy_init();
    struct texte recu = {0};
    curl_easy_setopt(client, CURLOPT_URL, url);
    curl_easy_setopt(client, CURLOPT_HTTPHEADER, entetes);
    curl_easy_setopt(client, CURLOPT_POSTFIELDS, corps);
    curl_easy_setopt(client, CURLOPT_TIMEOUT, 60L);
    curl_easy_setopt(client, CURLOPT_NOSIGNAL, 1L);
    curl_easy_setopt(client, CURLOPT_WRITEFUNCTION, recevoir);
    curl_easy_setopt(client, CURLOPT_WRITEDATA, &recu);
    char *rendu = NULL;
    int essais = atoi(reglage("ESSAIS", "3"));
    for (int essai = 1; !rendu; essai++) {
        long code = 0;
        free(recu.octets);
        recu = (struct texte){0};
        CURLcode issue = curl_easy_perform(client);
        curl_easy_getinfo(client, CURLINFO_RESPONSE_CODE, &code);
        if (issue == CURLE_OK && code == 200) {
            cJSON *r = cJSON_Parse(recu.octets), *total = cJSON_GetObjectItemCaseSensitive(cJSON_GetObjectItemCaseSensitive(r, "usage"), "total_tokens");
            const cJSON *premier = cJSON_GetArrayItem(cJSON_GetObjectItemCaseSensitive(r, "choices"), 0);
            const char *contenu = cJSON_GetStringValue(cJSON_GetObjectItemCaseSensitive(cJSON_GetObjectItemCaseSensitive(premier, "message"), "content"));
            if (premier && cJSON_IsNumber(total)) {
                *jetons = (long)total->valuedouble;
                rendu = strdup(contenu ? contenu : "");
            }
            cJSON_Delete(r);
            if (!rendu)
                snprintf(raison, taille, "réponse illisible");
            break;
        }
        snprintf(raison, taille, issue == CURLE_OK ? "code %ld" : "service injoignable", code);
        bool passager = issue != CURLE_OK || code == 429 || code >= 500;
        if (!passager || essai >= essais)
            break;
        long attente = atol(reglage("ATTENTE_MS", "500")) << (essai - 1);
        nanosleep(&(struct timespec){attente / 1000, attente % 1000 * 1000000}, NULL);
    }
    free(recu.octets);
    curl_easy_cleanup(client);
    curl_slist_free_all(entetes);
    return rendu;
}

/* ---- Évaluer ---- */

struct mesure {
    bool dans_format;
    char obtenu[64];
    long jetons;
};

struct travail {
    const struct prompt *prompt;
    const cJSON **cas;
    struct mesure *mesures;
    int total;
    atomic_int suivant;
    pthread_mutex_t verrou;
    char raison[128]; /* Protégée par le verrou. Vide : tout va bien. */
};

static void *ouvrier(void *contexte)
{
    struct travail *t = contexte;
    for (int i; (i = atomic_fetch_add(&t->suivant, 1)) < t->total;) {
        char raison[128], *corps = corps_json(t->prompt, champ(t->cas[i], "entree"));
        struct mesure *m = &t->mesures[i];
        char *texte = appeler(corps, &m->jetons, raison, sizeof raison);
        free(corps);
        if (!texte) {
            atomic_store(&t->suivant, t->total); /* Inutile de payer les cas suivants. */
            pthread_mutex_lock(&t->verrou);
            strcpy(t->raison, raison);
            pthread_mutex_unlock(&t->verrou);
            return NULL;
        }
        m->dans_format = interpreter(t->prompt, texte, m->obtenu, sizeof m->obtenu);
        free(texte);
    }
    return NULL;
}

static void imprimer(cJSON *objet)
{
    char *texte = cJSON_PrintUnformatted(objet);
    puts(texte);
    free(texte);
    cJSON_Delete(objet);
}

static int evaluer(const char *dossier, const char *fichier)
{
    struct prompt p = charger(dossier);
    struct texte brut = lire_ou_arreter("", fichier);
    cJSON *cas = lire_jsonl(brut.octets), *c;
    struct travail t = {.prompt = &p, .total = cJSON_GetArraySize(cas), .verrou = PTHREAD_MUTEX_INITIALIZER};
    t.cas = calloc((size_t)t.total + 1, sizeof *t.cas);
    t.mesures = calloc((size_t)t.total + 1, sizeof *t.mesures);
    int i = 0, nombre = atoi(reglage("PARALLELE", "4"));
    cJSON_ArrayForEach(c, cas)
    {
        champ(c, "id");
        champ(c, "entree");
        champ(c, "attendu");
        t.cas[i++] = c; /* Un tableau : dans cJSON, atteindre le n-ième élément demande de parcourir les précédents. */
    }
    pthread_t fils[64];
    nombre = nombre < 1 ? 1 : nombre > 64 ? 64 : nombre;
    for (i = 0; i < nombre; i++)
        if (pthread_create(&fils[i], NULL, ouvrier, &t))
            arreter(INCOMPLET, "impossible de créer un fil");
    for (i = 0; i < nombre; i++)
        pthread_join(fils[i], NULL);
    if (*t.raison)
        arreter(INCOMPLET, "évaluation incomplète, %s", t.raison);

    int reussis = 0, hors_format = 0;
    long jetons = 0;
    cJSON *rapport = cJSON_CreateObject(), *lignes = cJSON_CreateArray();
    for (i = 0; i < t.total; i++) {
        const struct mesure *m = &t.mesures[i];
        bool juste = m->dans_format && !strcmp(m->obtenu, champ(t.cas[i], "attendu"));
        cJSON *ligne = cJSON_CreateObject();
        cJSON_AddStringToObject(ligne, "id", champ(t.cas[i], "id"));
        cJSON_AddStringToObject(ligne, "attendu", champ(t.cas[i], "attendu"));
        cJSON_AddItemToObject(ligne, "obtenu", m->dans_format ? cJSON_CreateString(m->obtenu) : cJSON_CreateNull());
        cJSON_AddBoolToObject(ligne, "juste", juste);
        cJSON_AddItemToArray(lignes, ligne);
        reussis += juste;
        hors_format += !m->dans_format;
        jetons += m->jetons;
    }
    cJSON_AddStringToObject(rapport, "version", p.empreinte);
    cJSON_AddNumberToObject(rapport, "reussis", reussis);
    cJSON_AddNumberToObject(rapport, "total", t.total);
    cJSON_AddNumberToObject(rapport, "hors_format", hors_format);
    cJSON_AddNumberToObject(rapport, "jetons", (double)jetons);
    cJSON_AddItemToObject(rapport, "cas", lignes);
    imprimer(rapport);
    free(t.cas);
    free(t.mesures);
    free(brut.octets);
    free(p.consigne.octets);
    free(p.etiquettes.octets);
    cJSON_Delete(p.exemples);
    cJSON_Delete(cas);
    return FINI;
}

/* ---- Comparer ---- */

/* Test des signes : si le changement ne valait rien, quelle chance d'un écart au moins aussi grand ? */
static double probabilite(int gagnes, int perdus)
{
    int n = gagnes + perdus;
    double terme = -n * log(2), total = 0;
    for (int k = 0; k <= (gagnes < perdus ? gagnes : perdus); k++) {
        total += exp(terme);
        if (k < n)
            terme += log(n - k) - log(k + 1);
    }
    return fmin(1, 2 * total);
}

static int par_id(const void *a, const void *b)
{
    return strcmp(champ(*(cJSON *const *)a, "id"), champ(*(cJSON *const *)b, "id"));
}

/* Les cas d'un rapport, triés par identifiant. Le document reste à libérer par l'appelant. */
static const cJSON **ranger(const char *fichier, cJSON **document, int *total)
{
    struct texte brut = lire_ou_arreter("", fichier);
    *document = cJSON_Parse(brut.octets);
    free(brut.octets);
    const cJSON *cas = cJSON_GetObjectItemCaseSensitive(*document, "cas"), *c;
    if (!cJSON_IsArray(cas))
        arreter(USAGE, "rapport invalide : %s", fichier);
    *total = cJSON_GetArraySize(cas);
    const cJSON **liste = calloc((size_t)*total + 1, sizeof *liste);
    int i = 0;
    cJSON_ArrayForEach(c, cas) liste[i++] = c;
    qsort(liste, (size_t)*total, sizeof *liste, par_id);
    return liste;
}

static int comparer(const char *reference, const char *candidat)
{
    cJSON *a, *b;
    int total, autre;
    const cJSON **avant = ranger(reference, &a, &total), **apres = ranger(candidat, &b, &autre);
    bool memes = total && total == autre;
    for (int i = 0; memes && i < total; i++)
        memes = !strcmp(champ(avant[i], "id"), champ(apres[i], "id")) && !strcmp(champ(avant[i], "attendu"), champ(apres[i], "attendu"));
    if (!memes)
        arreter(USAGE, "les deux rapports ne portent pas sur les mêmes cas");
    cJSON *resultat = cJSON_CreateObject(), *gagnes = cJSON_AddArrayToObject(resultat, "gagnes"), *perdus = cJSON_AddArrayToObject(resultat, "perdus");
    for (int i = 0; i < total; i++) {
        bool ancien = cJSON_IsTrue(cJSON_GetObjectItemCaseSensitive(avant[i], "juste")), nouveau = cJSON_IsTrue(cJSON_GetObjectItemCaseSensitive(apres[i], "juste"));
        if (ancien != nouveau)
            cJSON_AddItemToArray(nouveau ? gagnes : perdus, cJSON_CreateString(champ(avant[i], "id")));
    }
    int plus = cJSON_GetArraySize(gagnes), moins = cJSON_GetArraySize(perdus);
    double p = probabilite(plus, moins);
    int code = moins > plus ? REFUSER : plus > moins && p <= atof(reglage("SEUIL", "0.05")) ? FINI : INDECIS; /* Au changement de faire ses preuves. */
    cJSON_AddNumberToObject(resultat, "p", round(p * 1e4) / 1e4);
    cJSON_AddStringToObject(resultat, "decision", code == REFUSER ? "refuser" : code == FINI ? "accepter" : "indecis");
    imprimer(resultat);
    free(avant);
    free(apres);
    cJSON_Delete(a);
    cJSON_Delete(b);
    return code;
}

int main(int nombre, char **a)
{
    curl_global_init(CURL_GLOBAL_DEFAULT);
    if (nombre == 4 && !strcmp(a[1], "evaluer") && getenv("LLM_BASE_URL"))
        return evaluer(a[2], a[3]);
    if (nombre == 4 && !strcmp(a[1], "comparer"))
        return comparer(a[2], a[3]);
    arreter(USAGE, "usage : LLM_BASE_URL=… banc evaluer DOSSIER cas.jsonl | banc comparer reference.json candidat.json");
}
