/* Observatoire : choisir un acteur selon un besoin, surveiller l'état des projets. */
#define _POSIX_C_SOURCE 200809L
#include <cjson/cJSON.h>
#include <curl/curl.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <strings.h>
#include <time.h>

enum { SUCCES = 0, CHANGEMENT = 1, USAGE = 2, INCERTAIN = 3 };

struct texte {
    char *octets;
    size_t longueur;
};

static _Noreturn void abandonner(const char *message)
{
    fprintf(stderr, "entrée invalide : %s\n", message);
    exit(USAGE);
}

static const char *variable(const char *nom, const char *defaut)
{
    const char *valeur = getenv(nom);
    return valeur && *valeur ? valeur : defaut;
}

static const cJSON *champ(const cJSON *objet, const char *nom)
{
    return cJSON_GetObjectItemCaseSensitive(objet, nom);
}

/* Un texte obligatoire. NULL ne doit jamais atteindre strcmp. */
static const char *chaine(const cJSON *objet, const char *nom)
{
    const char *valeur = cJSON_GetStringValue(champ(objet, nom));
    if (!valeur)
        abandonner(nom);
    return valeur;
}

static cJSON *lire(const char *chemin)
{
    FILE *fichier = fopen(chemin, "rb");
    if (!fichier)
        abandonner("fichier illisible");
    struct texte t = {0};
    char bloc[8192];
    for (size_t lus; (lus = fread(bloc, 1, sizeof bloc, fichier)) > 0;) {
        char *plus = realloc(t.octets, t.longueur + lus + 1);
        if (!plus)
            abandonner("mémoire insuffisante");
        t.octets = plus;
        memcpy(t.octets + t.longueur, bloc, lus);
        t.longueur += lus;
        t.octets[t.longueur] = '\0';
    }
    fclose(fichier);
    cJSON *racine = t.octets ? cJSON_ParseWithOpts(t.octets, NULL, true) : NULL;
    free(t.octets);
    if (!racine)
        abandonner("JSON illisible");
    return racine;
}

static void ajouter(cJSON *liste, const char *cle1, const char *valeur1, const char *cle2, const char *valeur2, const char *cle3, const char *valeur3)
{
    cJSON *objet = cJSON_CreateObject();
    cJSON_AddStringToObject(objet, cle1, valeur1);
    cJSON_AddStringToObject(objet, cle2, valeur2);
    if (cle3)
        cJSON_AddStringToObject(objet, cle3, valeur3);
    cJSON_AddItemToArray(liste, objet);
}

/* Vrai si la fiche est écartée. La raison est alors écrite dans « raison ». */
static bool ecartee(const cJSON *fiche, const cJSON *besoin, char *raison, size_t taille)
{
    const char *etat = chaine(fiche, "etat"), *licence = chaine(fiche, "type_licence");
    if (!strcmp(etat, "archivé") || !strcmp(etat, "arrêté") || !strcmp(etat, "introuvable")) {
        snprintf(raison, taille, "état : %s", etat);
        return true;
    }
    if (cJSON_IsTrue(champ(besoin, "licence_libre")) && strcmp(licence, "libre")) {
        snprintf(raison, taille, "licence : %s", licence);
        return true;
    }
    const cJSON *notes = champ(champ(besoin, "notes"), chaine(fiche, "nom")), *poids;
    const char *absent = NULL; /* Le premier dans l'ordre alphabétique, quel que soit l'ordre du fichier. */
    cJSON_ArrayForEach(poids, champ(besoin, "poids"))
        if (!champ(notes, poids->string) && (!absent || strcmp(poids->string, absent) < 0))
            absent = poids->string;
    if (absent)
        snprintf(raison, taille, "note absente : %s", absent);
    return absent != NULL;
}

struct retenu {
    const char *nom;
    long long note;
};

static int comparer(const void *a, const void *b)
{
    const struct retenu *x = a, *y = b;
    return x->note != y->note ? (x->note < y->note) - (x->note > y->note) : strcmp(x->nom, y->nom);
}

static int choisir(const cJSON *fiches, const cJSON *besoin, cJSON *resultat)
{
    const cJSON *poids = champ(besoin, "poids"), *p, *fiche;
    const char *couche = chaine(besoin, "couche");
    long long total = 0;
    if (!cJSON_IsBool(champ(besoin, "licence_libre")) || !cJSON_IsObject(champ(besoin, "notes")))
        abandonner("besoin incomplet");
    cJSON_ArrayForEach(p, poids) total += (long long)cJSON_GetNumberValue(p);
    if (total <= 0)
        abandonner("la somme des poids doit être positive");

    struct retenu *retenus = calloc((size_t)cJSON_GetArraySize(fiches) + 1, sizeof *retenus);
    if (!retenus)
        abandonner("mémoire insuffisante");
    size_t nombre = 0;
    cJSON *liste = cJSON_AddArrayToObject(resultat, "retenus"), *ecartes = cJSON_AddArrayToObject(resultat, "ecartes");
    cJSON_ArrayForEach(fiche, fiches) {
        char raison[256];
        if (strcmp(chaine(fiche, "couche"), couche))
            continue;
        if (ecartee(fiche, besoin, raison, sizeof raison)) {
            ajouter(ecartes, "nom", chaine(fiche, "nom"), "raison", raison, NULL, NULL);
            continue;
        }
        long long somme = 0;
        const cJSON *notes = champ(champ(besoin, "notes"), chaine(fiche, "nom"));
        cJSON_ArrayForEach(p, poids) somme += (long long)cJSON_GetNumberValue(p) * (long long)cJSON_GetNumberValue(champ(notes, p->string));
        /* Note en centièmes, arrondie en calcul entier : même résultat dans tous les langages. */
        retenus[nombre++] = (struct retenu){chaine(fiche, "nom"), (200 * somme + total) / (2 * total)};
    }
    qsort(retenus, nombre, sizeof *retenus, comparer);
    for (size_t i = 0; i < nombre; i++) {
        cJSON *objet = cJSON_CreateObject();
        cJSON_AddStringToObject(objet, "nom", retenus[i].nom);
        cJSON_AddNumberToObject(objet, "note", (double)retenus[i].note);
        cJSON_AddItemToArray(liste, objet);
    }
    free(retenus);
    return nombre ? SUCCES : CHANGEMENT;
}

static size_t recevoir(char *donnees, size_t unite, size_t nombre, void *contexte)
{
    struct texte *t = contexte;
    size_t longueur = unite * nombre;
    char *plus = realloc(t->octets, t->longueur + longueur + 1);
    if (!plus)
        return 0; /* curl arrête la lecture et signale une erreur. */
    t->octets = plus;
    memcpy(t->octets + t->longueur, donnees, longueur);
    t->longueur += longueur;
    t->octets[t->longueur] = '\0';
    return longueur;
}

/* Rend le code HTTP. 0 signifie : aucune réponse exploitable. */
static long interroger(CURL *client, const char *base, const char *depot, const char *jeton, cJSON **corps)
{
    char url[1024], autorisation[512];
    if (snprintf(url, sizeof url, "%s/repos/%s", base, depot) >= (int)sizeof url
        || snprintf(autorisation, sizeof autorisation, "Authorization: Bearer %s", jeton) >= (int)sizeof autorisation)
        return 0;
    struct curl_slist *entetes = curl_slist_append(NULL, "Accept: application/vnd.github+json");
    if (*jeton)
        entetes = curl_slist_append(entetes, autorisation);
    struct texte t = {0};
    long code = 0;
    curl_easy_setopt(client, CURLOPT_URL, url);
    curl_easy_setopt(client, CURLOPT_USERAGENT, "observatoire");
    curl_easy_setopt(client, CURLOPT_HTTPHEADER, entetes);
    curl_easy_setopt(client, CURLOPT_FOLLOWLOCATION, 1L); /* Un projet renommé répond 301. curl n'envoie pas le jeton à un autre hôte. */
    curl_easy_setopt(client, CURLOPT_TIMEOUT, 10L);
    curl_easy_setopt(client, CURLOPT_WRITEFUNCTION, recevoir);
    curl_easy_setopt(client, CURLOPT_WRITEDATA, &t);
    if (curl_easy_perform(client) == CURLE_OK)
        curl_easy_getinfo(client, CURLINFO_RESPONSE_CODE, &code);
    if (code == 200) {
        *corps = cJSON_Parse(t.octets ? t.octets : "");
        if (!cJSON_IsString(champ(*corps, "full_name")) || !cJSON_IsBool(champ(*corps, "archived"))
            || !cJSON_IsString(champ(*corps, "pushed_at")))
            code = 0;
    }
    curl_slist_free_all(entetes);
    free(t.octets);
    return code;
}

/* Jours depuis le 1er janvier 1970. L'année commence en mars : le 29 février devient le dernier jour. */
static long jours(const char *date)
{
    int annee, mois, jour;
    if (sscanf(date, "%4d-%2d-%2d", &annee, &mois, &jour) != 3 || mois < 1 || mois > 12 || jour < 1 || jour > 31)
        abandonner("date");
    long a = mois > 2 ? annee : annee - 1, m = mois > 2 ? mois - 3 : mois + 9;
    return 365 * a + a / 4 - a / 100 + a / 400 + (153 * m + 2) / 5 + jour - 1 - 719468;
}

static int veiller(const cJSON *fiches, const char *base, const char *jeton, long jour, long seuil, cJSON *bilan)
{
    static const char PREFIXE[] = "https://github.com/";
    cJSON *changements = cJSON_AddArrayToObject(bilan, "changements"), *deplaces = cJSON_AddArrayToObject(bilan, "deplaces");
    cJSON *non_verifies = cJSON_AddArrayToObject(bilan, "non_verifies");
    int verifies = 0;
    bool quota_epuise = false;
    const cJSON *fiche;
    CURL *client = curl_easy_init();
    if (!client)
        abandonner("client HTTP");
    cJSON_ArrayForEach(fiche, fiches) {
        const char *depot = cJSON_GetStringValue(champ(fiche, "depot")), *nom = chaine(fiche, "nom"), *avant = chaine(fiche, "etat");
        if (!depot || strncmp(depot, PREFIXE, sizeof PREFIXE - 1))
            continue;
        depot += sizeof PREFIXE - 1;
        cJSON *corps = NULL;
        long code = quota_epuise ? 0 : interroger(client, base, depot, jeton, &corps);
        quota_epuise = quota_epuise || code == 403 || code == 429;
        if (code != 200 && code != 404) {
            cJSON_AddItemToArray(non_verifies, cJSON_CreateString(nom));
            cJSON_Delete(corps);
            continue;
        }
        verifies++;
        const char *apres = code == 404 ? "introuvable" : cJSON_IsTrue(champ(corps, "archived")) ? "archivé"
            : jour - jours(chaine(corps, "pushed_at")) > seuil ? "peu actif" : "actif";
        if (strcmp(apres, avant))
            ajouter(changements, "nom", nom, "avant", avant, "apres", apres);
        if (corps && strcasecmp(chaine(corps, "full_name"), depot))
            ajouter(deplaces, "nom", nom, "vers", chaine(corps, "full_name"), NULL, NULL);
        cJSON_Delete(corps);
    }
    curl_easy_cleanup(client);
    cJSON_AddNumberToObject(bilan, "verifies", verifies);
    return cJSON_GetArraySize(changements) ? CHANGEMENT : cJSON_GetArraySize(non_verifies) ? INCERTAIN : SUCCES;
}

int main(int nombre, char **arguments)
{
    bool choix = nombre == 4 && !strcmp(arguments[1], "choisir"), veille = nombre == 3 && !strcmp(arguments[1], "veiller");
    if (!choix && !veille) {
        fputs("usage : observatoire choisir CATALOGUE BESOIN | veiller CATALOGUE\n", stderr);
        return USAGE;
    }
    cJSON *fiches = lire(arguments[2]), *besoin = choix ? lire(arguments[3]) : NULL, *resultat = cJSON_CreateObject();
    if (!cJSON_IsArray(fiches))
        abandonner("catalogue");
    int code;
    if (choix) {
        code = choisir(fiches, besoin, resultat);
    } else {
        const char *date = variable("AUJOURD_HUI", "");
        long jour = *date ? jours(date) : (long)(time(NULL) / 86400);
        code = veiller(fiches, variable("GITHUB_API", "https://api.github.com"), variable("GITHUB_TOKEN", ""), jour,
                       strtol(variable("SEUIL_JOURS", "180"), NULL, 10), resultat);
    }
    char *texte = cJSON_Print(resultat);
    puts(texte);
    free(texte);
    cJSON_Delete(resultat);
    cJSON_Delete(besoin);
    cJSON_Delete(fiches);
    return code;
}
