/* Serveur MCP, révision 2026-07-28. Sans argument : entrée et sortie standard. « http PORT » : Streamable HTTP. */
#define _POSIX_C_SOURCE 200809L
#include <arpa/inet.h>
#include <cjson/cJSON.h>
#include <dirent.h>
#include <errno.h>
#include <openssl/crypto.h>
#include <openssl/hmac.h>
#include <openssl/rand.h>
#include <pthread.h>
#include <stdarg.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <strings.h>
#include <sys/socket.h>
#include <sys/stat.h>
#include <sys/time.h>
#include <time.h>
#include <unistd.h>

#define VERSION "2026-07-28"
#define P "io.modelcontextprotocol/"
#define DESCRIPTION "/.well-known/oauth-protected-resource/mcp"
#define JOURNAL "journal:///"
enum { OCTETS_MAX = 1 << 20, FIN_JOURNAL = 4000, ENTETES_MAX = 32 * 1024, DROITS_MAX = 256 };

struct identite {
    char nom[128], droits[DROITS_MAX];
};

/* Tout échec est décrit ici. code == 0 : aucun. En C, chaque fonction doit rendre la main et l'appelant regarder. */
struct echec {
    int code;
    const char *message, *droit;
    cJSON *data;
};

static void *exiger(void *p)
{
    if (!p) {
        fputs("mémoire épuisée\n", stderr);
        abort();
    }
    return p;
}

static char *composer(const char *format, ...)
{
    va_list a, b;
    va_start(a, format);
    va_copy(b, a);
    const int n = vsnprintf(NULL, 0, format, a);
    char *texte = exiger(malloc((size_t)n + 1));
    vsnprintf(texte, (size_t)n + 1, format, b);
    va_end(a);
    va_end(b);
    return texte;
}

static const char *reglage(const char *nom, const char *defaut)
{
    const char *v = getenv(nom);
    return v ? v : defaut;
}

static double maintenant(void)
{
    struct timespec t;
    clock_gettime(CLOCK_REALTIME, &t);
    return (double)t.tv_sec + (double)t.tv_nsec / 1e9;
}

static const char *texte_de(const cJSON *o, const char *nom)
{
    return cJSON_GetStringValue(cJSON_GetObjectItemCaseSensitive(o, nom));
}

static bool egal(const char *a, const char *b)
{
    return a && b && strcmp(a, b) == 0;
}

/* « agir » est-il l'un des mots de « lire agir » ? strstr trouverait aussi « reagir ». */
static bool contient(const char *liste, const char *mot, char separateur)
{
    const size_t n = strlen(mot);
    for (const char *p = liste; n && (p = strstr(p, mot)); p += n)
        if ((p == liste || p[-1] == separateur) && (p[n] == separateur || !p[n]))
            return true;
    return false;
}

/* ---- Jetons signés : la même fonction sert au jeton d'accès et à l'état confié au client ---- */

static const char ALPHABET[] = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_";

static char *b64(const unsigned char *octets, size_t n)
{
    char *sortie = exiger(malloc(n * 4 / 3 + 3)), *s = sortie;
    unsigned reste = 0;
    int bits = 0;
    for (size_t i = 0; i < n; i++) {
        reste = reste << 8 | octets[i];
        for (bits += 8; bits >= 6;)
            *s++ = ALPHABET[reste >> (bits -= 6) & 63];
        reste &= (1U << bits) - 1;
    }
    if (bits)
        *s++ = ALPHABET[reste << (6 - bits) & 63];
    *s = '\0';
    return sortie;
}

/* Accepte les deux alphabets : l'en-tête Mcp-Name emploie l'autre. Le résultat est aussi terminé par un zéro. */
static unsigned char *deb64(const char *texte, size_t n, size_t *taille)
{
    while (n && texte[n - 1] == '=')
        n--;
    unsigned char *sortie = exiger(malloc(n * 3 / 4 + 1));
    unsigned reste = 0;
    int bits = 0;
    *taille = 0;
    for (size_t i = 0; i < n; i++) {
        const char c = texte[i] == '+' ? '-' : texte[i] == '/' ? '_' : texte[i];
        const char *rang = c ? strchr(ALPHABET, c) : NULL;
        if (!rang || n % 4 == 1) {
            free(sortie);
            return NULL;
        }
        reste = reste << 6 | (unsigned)(rang - ALPHABET);
        if ((bits += 6) >= 8) {
            sortie[(*taille)++] = (unsigned char)(reste >> (bits -= 8));
            reste &= (1U << bits) - 1;
        }
    }
    sortie[*taille] = '\0';
    return sortie;
}

static void signature(const char *texte, size_t n, const char *cle, unsigned char s[32])
{
    exiger(HMAC(EVP_sha256(), cle, (int)strlen(cle), (const unsigned char *)texte, n, s, NULL));
}

static char *signer(const cJSON *charge, const char *cle)
{
    static const char entete[] = "{\"alg\":\"HS256\",\"typ\":\"JWT\"}";
    char *brut = exiger(cJSON_PrintUnformatted(charge));
    char *a = b64((const unsigned char *)entete, sizeof entete - 1), *b = b64((unsigned char *)brut, strlen(brut)), *texte = composer("%s.%s", a, b);
    unsigned char s[32];
    signature(texte, strlen(texte), cle, s);
    char *c = b64(s, sizeof s), *jeton = composer("%s.%s", texte, c);
    free(brut), free(a), free(b), free(c), free(texte);
    return jeton;
}

static cJSON *partie(const char *debut, const char *fin)
{
    size_t n;
    unsigned char *octets = deb64(debut, (size_t)(fin - debut), &n);
    cJSON *o = octets ? cJSON_Parse((char *)octets) : NULL;
    free(octets);
    return o;
}

/* Rend la charge, ou NULL. L'algorithme est imposé ici : celui que propose le jeton ne nous engage pas. */
static cJSON *ouvrir(const char *jeton, const char *cle)
{
    const char *a = jeton ? strchr(jeton, '.') : NULL, *b = a ? strrchr(jeton, '.') : NULL;
    if (!a || a == b)
        return NULL;
    size_t n;
    unsigned char attendue[32], *recue = deb64(b + 1, strlen(b + 1), &n);
    signature(jeton, (size_t)(b - jeton), cle, attendue);
    cJSON *entete = partie(jeton, a), *charge = NULL;
    if (recue && n == sizeof attendue && CRYPTO_memcmp(recue, attendue, n) == 0 && egal(texte_de(entete, "alg"), "HS256"))
        charge = partie(a + 1, b);
    const cJSON *fin = cJSON_GetObjectItemCaseSensitive(charge, "exp");
    if (!cJSON_IsNumber(fin) || fin->valuedouble <= maintenant()) {
        cJSON_Delete(charge);
        charge = NULL;
    }
    cJSON_Delete(entete);
    free(recue);
    return charge;
}

/* ---- Le métier ---- */

static char *lire_fichier(const char *chemin, size_t *taille)
{
    FILE *f = fopen(chemin, "rb");
    if (!f)
        return NULL;
    char *octets = NULL;
    size_t n = 0;
    do {
        octets = exiger(realloc(octets, n + 65536 + 1));
        n += fread(octets + n, 1, 65536, f);
    } while (!feof(f) && !ferror(f));
    fclose(f);
    octets[n] = '\0';
    *taille = n;
    return octets;
}

static cJSON *texte(char *message, bool erreur)       /* Prend possession du message. */
{
    cJSON *r = cJSON_CreateObject(), *bloc = cJSON_CreateObject();
    cJSON_AddStringToObject(bloc, "type", "text");
    cJSON_AddStringToObject(bloc, "text", message);
    cJSON_AddItemToArray(cJSON_AddArrayToObject(r, "content"), bloc);
    cJSON_AddBoolToObject(r, "isError", erreur);
    free(message);
    return r;
}

/* Le numéro rend l'action unique, même si la demande est rejouée. */
static cJSON *redemarrer(const char *service, const char *qui, const char *numero, struct echec *e)
{
    static pthread_mutex_t verrou = PTHREAD_MUTEX_INITIALIZER;
    char *chemin = composer("%s/actions.jsonl", reglage("DONNEES", "."));
    size_t n;
    bool faite = false;
    pthread_mutex_lock(&verrou);
    char *deja = lire_fichier(chemin, &n), *suite = NULL;
    for (char *l = deja ? strtok_r(deja, "\n", &suite) : NULL; l; l = strtok_r(NULL, "\n", &suite)) {
        cJSON *a = cJSON_Parse(l);
        faite |= egal(texte_de(a, "numero"), numero);
        cJSON_Delete(a);
    }
    FILE *f = faite ? NULL : fopen(chemin, "a");
    if (f) {
        cJSON *a = cJSON_CreateObject();
        cJSON_AddStringToObject(a, "service", service);
        cJSON_AddStringToObject(a, "qui", qui);
        cJSON_AddStringToObject(a, "numero", numero);
        char *ligne = exiger(cJSON_PrintUnformatted(a));
        fprintf(f, "%s\n", ligne);
        free(ligne);
        cJSON_Delete(a);
    }
    const bool ecrite = f && fclose(f) == 0;
    pthread_mutex_unlock(&verrou);
    free(deja), free(chemin);
    if (!faite && !ecrite) {
        *e = (struct echec){.code = -32603, .message = "erreur interne"};
        return NULL;
    }
    return texte(composer("%s : redémarrage %s", service, faite ? "déjà fait" : "demandé"), false);
}

#define SCHEMA "{\"type\":\"object\",\"required\":[\"service\"],\"additionalProperties\":false," \
               "\"properties\":{\"service\":{\"type\":\"string\",\"description\":\"Nom du service, par exemple atlas\"}}}"
static const struct {
    const char *nom, *droit, *definition;
} OUTILS[] = {
    {"etat_service", "lire", "{\"name\":\"etat_service\",\"title\":\"État d'un service\",\"description\":\"Donne l'état d'un service. Ne change rien.\","
                             "\"inputSchema\":" SCHEMA ",\"annotations\":{\"readOnlyHint\":true}}"},
    {"redemarrer_service", "agir", "{\"name\":\"redemarrer_service\",\"title\":\"Redémarrer un service\",\"description\":\"Redémarre un service, après l'accord d'une personne.\","
                                   "\"inputSchema\":" SCHEMA ",\"annotations\":{\"readOnlyHint\":false,\"destructiveHint\":true}}"},
};
enum { NB_OUTILS = sizeof OUTILS / sizeof *OUTILS };

static cJSON *demander(const char *service, const struct identite *qui, const char *cle)
{
    unsigned char h[8];
    if (RAND_bytes(h, sizeof h) != 1)
        abort();
    char numero[17];
    for (int i = 0; i < 8; i++)
        snprintf(numero + 2 * i, 3, "%02x", h[i]);
    cJSON *etat = cJSON_CreateObject();
    cJSON_AddStringToObject(etat, "qui", qui->nom);
    cJSON_AddStringToObject(etat, "service", service);
    cJSON_AddStringToObject(etat, "numero", numero);
    cJSON_AddNumberToObject(etat, "exp", maintenant() + strtod(reglage("DUREE_ETAT", "300"), NULL));
    char *jeton = signer(etat, cle), *message = composer("Redémarrer %s ?", service);
    cJSON *r = exiger(cJSON_Parse("{\"resultType\":\"input_required\",\"inputRequests\":{\"accord\":{\"method\":\"elicitation/create\",\"params\":{\"mode\":\"form\","
                                  "\"requestedSchema\":{\"type\":\"object\",\"properties\":{\"confirmer\":{\"type\":\"boolean\",\"title\":\"Je confirme\"}},"
                                  "\"required\":[\"confirmer\"]}}}}}"));
    cJSON *accord = cJSON_GetObjectItem(cJSON_GetObjectItem(r, "inputRequests"), "accord");
    cJSON_AddStringToObject(cJSON_GetObjectItem(accord, "params"), "message", message);
    cJSON_AddStringToObject(r, "requestState", jeton);
    cJSON_Delete(etat);
    free(jeton), free(message);
    return r;
}

static int par_nom(const void *a, const void *b)
{
    return strcmp(*(char *const *)a, *(char *const *)b);
}

static cJSON *service_inconnu(const cJSON *connus)
{
    char *noms[64], *liste = composer("Service inconnu. Services :");
    size_t n = 0;
    for (const cJSON *s = connus->child; s && n < 64; s = s->next)
        noms[n++] = s->string;
    qsort(noms, n, sizeof *noms, par_nom);
    for (size_t i = 0; i < n; i++) {
        char *suite = composer("%s%s %s", liste, i ? "," : "", noms[i]);
        free(liste);
        liste = suite;
    }
    return texte(liste, true);                         /* Le modèle peut se corriger. */
}

static cJSON *appeler_connu(const char *nom, const cJSON *params, const cJSON *client, const struct identite *qui, const cJSON *connus, struct echec *e)
{
    const cJSON *arguments = cJSON_GetObjectItemCaseSensitive(params, "arguments");
    const char *service = texte_de(arguments, "service"), *cle = reglage("SECRET_ETAT", "");
    const char *vaut = service ? texte_de(connus, service) : NULL;
    if (cJSON_GetArraySize(arguments) != 1 || !vaut)
        return service_inconnu(connus);
    if (egal(nom, "etat_service"))
        return texte(composer("%s : %s", service, vaut), false);
    const cJSON *retour = cJSON_GetObjectItemCaseSensitive(params, "requestState");
    if (!retour) {                                     /* Premier passage : demander. */
        if (cJSON_HasObjectItem(client, "elicitation"))
            return demander(service, qui, cle);
        *e = (struct echec){-32021, "ce client ne sait pas interroger une personne", NULL, cJSON_Parse("{\"requiredCapabilities\":{\"elicitation\":{}}}")};
        return NULL;
    }
    cJSON *etat = ouvrir(cJSON_GetStringValue(retour), cle), *r = NULL;   /* Second passage : l'état revient du client. */
    if (!etat || !egal(texte_de(etat, "qui"), qui->nom) || !egal(texte_de(etat, "service"), service)) {
        *e = (struct echec){.code = -32602, .message = "état refusé : falsifié, périmé, ou émis pour une autre demande"};
    } else {
        const cJSON *accord = cJSON_GetObjectItemCaseSensitive(cJSON_GetObjectItemCaseSensitive(params, "inputResponses"), "accord");
        const cJSON *oui = cJSON_GetObjectItemCaseSensitive(cJSON_GetObjectItemCaseSensitive(accord, "content"), "confirmer");
        r = egal(texte_de(accord, "action"), "accept") && cJSON_IsTrue(oui)
                ? redemarrer(service, qui->nom, texte_de(etat, "numero"), e)
                : texte(composer("%s : annulé, la personne n'a pas confirmé", service), false);
    }
    cJSON_Delete(etat);
    return r;
}

static cJSON *appeler(const cJSON *params, const cJSON *client, const struct identite *qui, struct echec *e)
{
    const char *nom = texte_de(params, "name"), *droit = NULL;
    for (size_t i = 0; i < NB_OUTILS; i++)
        if (egal(nom, OUTILS[i].nom))
            droit = OUTILS[i].droit;
    if (!droit) {
        *e = (struct echec){.code = -32602, .message = "outil inconnu"};
        return NULL;
    }
    if (!contient(qui->droits, droit, ' ')) {
        *e = (struct echec){.code = 403, .message = "droit manquant", .droit = droit};
        return NULL;
    }
    size_t n;
    char *chemin = composer("%s/services.json", reglage("DONNEES", ".")), *brut = lire_fichier(chemin, &n);
    cJSON *connus = brut ? cJSON_Parse(brut) : NULL, *r = NULL;
    if (connus)
        r = appeler_connu(nom, params, client, qui, connus, e);
    else
        *e = (struct echec){.code = -32603, .message = "erreur interne"};
    cJSON_Delete(connus);
    free(brut), free(chemin);
    return r;
}

static int est_journal(const struct dirent *d)
{
    const size_t n = strlen(d->d_name);
    if (n < 5 || strcmp(d->d_name + n - 4, ".log") != 0)
        return 0;
    struct stat s;
    char *chemin = composer("%s/journaux/%s", reglage("DONNEES", "."), d->d_name);
    const bool ordinaire = lstat(chemin, &s) == 0 && S_ISREG(s.st_mode);   /* lstat ne suit pas les liens symboliques. */
    free(chemin);
    return ordinaire;
}

/* uri == NULL : la liste des journaux. Sinon, le contenu de celui-là. */
static cJSON *ressources(const char *uri, struct echec *e)
{
    struct dirent **fichiers;
    char *dossier = composer("%s/journaux", reglage("DONNEES", "."));
    const int nombre = scandir(dossier, &fichiers, est_journal, alphasort);
    cJSON *r = cJSON_CreateObject(), *liste = cJSON_AddArrayToObject(r, uri ? "contents" : "resources");
    for (int i = 0; i < nombre; i++) {
        const char *nom = fichiers[i]->d_name;
        char *celle_ci = composer(JOURNAL "%s", nom);  /* On compare des URI entières : aucun chemin n'est construit avec celle du client. */
        if (!uri || strcmp(uri, celle_ci) == 0) {
            cJSON *x = cJSON_CreateObject();
            cJSON_AddStringToObject(x, "uri", celle_ci);
            cJSON_AddStringToObject(x, "mimeType", "text/plain");
            if (uri) {
                size_t n = 0;
                char *chemin = composer("%s/%s", dossier, nom), *octets = lire_fichier(chemin, &n), *debut = octets;
                if (n > FIN_JOURNAL) {
                    debut = strchr(octets + n - FIN_JOURNAL, '\n');
                    debut = debut ? debut + 1 : octets + n;
                }
                cJSON_AddStringToObject(x, "text", debut ? debut : "");
                free(octets), free(chemin);
            } else {
                cJSON_AddStringToObject(x, "name", nom);
            }
            cJSON_AddItemToArray(liste, x);
        }
        free(celle_ci), free(fichiers[i]);
    }
    if (nombre >= 0)
        free(fichiers);
    free(dossier);
    if (nombre < 0)
        *e = (struct echec){.code = -32603, .message = "erreur interne"};
    else if (uri && !cJSON_GetArraySize(liste)) {
        *e = (struct echec){.code = -32602, .message = "ressource inconnue", .data = cJSON_CreateObject()};
        cJSON_AddStringToObject(e->data, "uri", uri);
    }
    if (!e->code)
        return r;
    cJSON_Delete(r);
    return NULL;
}

/* ---- Le protocole : une demande entre, une réponse sort, rien n'est retenu entre les deux ---- */

static cJSON *cache(cJSON *resultat, const char *portee)
{
    if (resultat) {
        cJSON_AddNumberToObject(resultat, "ttlMs", 60000);
        cJSON_AddStringToObject(resultat, "cacheScope", portee);
    }
    return resultat;
}

static cJSON *repondre(const char *methode, const cJSON *params, const cJSON *client, const struct identite *qui, struct echec *e)
{
    if (egal(methode, "server/discover"))
        return cache(cJSON_Parse("{\"supportedVersions\":[\"" VERSION "\"],\"capabilities\":{\"tools\":{},\"resources\":{}},"
                                 "\"instructions\":\"Supervision des services. Lire l'état avant de redémarrer.\"}"), "public");
    if (egal(methode, "tools/list")) {
        cJSON *r = cJSON_CreateObject(), *liste = cJSON_AddArrayToObject(r, "tools");
        for (size_t i = 0; i < NB_OUTILS; i++)
            if (contient(qui->droits, OUTILS[i].droit, ' '))
                cJSON_AddItemToArray(liste, cJSON_Parse(OUTILS[i].definition));
        return cache(r, "private");
    }
    if (egal(methode, "tools/call"))
        return appeler(params, client, qui, e);
    if (egal(methode, "resources/list"))
        return cache(ressources(NULL, e), "private");
    if (egal(methode, "resources/read")) {
        const char *uri = texte_de(params, "uri");
        return cache(ressources(uri ? uri : "", e), "private");
    }
    *e = (struct echec){.code = -32601, .message = "méthode inconnue en version " VERSION};
    return NULL;
}

/* Vérifie l'enveloppe, puis répond. Une notification met *muette à vrai. */
static cJSON *valider(const cJSON *message, cJSON *reponse, const struct identite *qui, bool *muette, struct echec *e)
{
    const char *methode = texte_de(message, "method");
    const cJSON *id = cJSON_GetObjectItemCaseSensitive(message, "id"), *params = cJSON_GetObjectItemCaseSensitive(message, "params");
    if (!methode || !egal(texte_de(message, "jsonrpc"), "2.0")) {
        *e = (struct echec){.code = -32600, .message = "message JSON-RPC attendu"};
        return NULL;
    }
    if ((*muette = !id))
        return NULL;
    if (!cJSON_IsString(id) && !(cJSON_IsNumber(id) && id->valuedouble == (double)(long long)id->valuedouble)) {
        *e = (struct echec){.code = -32600, .message = "id doit être un texte ou un entier"};
        return NULL;
    }
    cJSON_AddItemToObject(reponse, "id", cJSON_Duplicate(id, true));       /* Inconnu, il est omis : le schéma n'admet pas null. */
    const cJSON *meta = cJSON_GetObjectItemCaseSensitive(params, "_meta"), *client = cJSON_GetObjectItemCaseSensitive(meta, P "clientCapabilities");
    const char *version = texte_de(meta, P "protocolVersion");
    if ((!version && egal(methode, "initialize")) || (version && !egal(version, VERSION))) {   /* Un client ancien doit comprendre pourquoi. */
        const char *demandee = version ? version : texte_de(params, "protocolVersion");
        *e = (struct echec){-32022, "version non prise en charge ; ce serveur parle : " VERSION, NULL, cJSON_Parse("{\"supported\":[\"" VERSION "\"]}")};
        cJSON_AddStringToObject(e->data, "requested", demandee ? demandee : "");
        return NULL;
    }
    if (!version || !cJSON_IsObject(client)) {
        *e = (struct echec){.code = -32602, .message = "_meta doit porter protocolVersion et clientCapabilities"};
        return NULL;
    }
    return repondre(methode, params, client, qui, e);
}

static void auditer(const cJSON *message, const struct identite *qui, const char *verdict, double debut)
{
    const cJSON *params = cJSON_GetObjectItemCaseSensitive(message, "params");
    const char *methode = texte_de(message, "method"), *nom = texte_de(params, "name"), *cible = nom ? nom : texte_de(params, "uri");
    cJSON *a = cJSON_CreateObject();
    cJSON_AddItemToObject(a, "audit", methode ? cJSON_CreateString(methode) : cJSON_CreateNull());
    cJSON_AddItemToObject(a, "cible", cible ? cJSON_CreateString(cible) : cJSON_CreateNull());
    cJSON_AddStringToObject(a, "qui", qui->nom);
    cJSON_AddStringToObject(a, "verdict", verdict);
    cJSON_AddNumberToObject(a, "ms", (double)(long)((maintenant() - debut) * 1000));
    char *ligne = exiger(cJSON_PrintUnformatted(a));
    fprintf(stderr, "%s\n", ligne);
    free(ligne);
    cJSON_Delete(a);
}

/* Rend le statut HTTP. *reponse reste NULL pour une notification. */
static int traiter(const cJSON *message, const struct identite *qui, cJSON **reponse)
{
    const double debut = maintenant();
    struct echec e = {0};
    bool muette = false;
    char verdict[32] = "ok";
    int statut = 200;
    cJSON *r = cJSON_CreateObject();
    cJSON_AddStringToObject(r, "jsonrpc", "2.0");
    cJSON *resultat = valider(message, r, qui, &muette, &e);
    if (muette) {
        cJSON_Delete(r);
        r = NULL;
        statut = 202;
    } else if (e.code) {
        cJSON *erreur = cJSON_AddObjectToObject(r, "error");
        cJSON_AddNumberToObject(erreur, "code", e.code);
        if (e.droit) {
            char *m = composer("%s : %s", e.message, e.droit);
            cJSON_AddStringToObject(erreur, "message", m);
            free(m);
            cJSON_AddStringToObject(cJSON_AddObjectToObject(erreur, "data"), "droit", e.droit);
        } else {
            cJSON_AddStringToObject(erreur, "message", e.message);
            if (e.data)
                cJSON_AddItemToObject(erreur, "data", e.data);
        }
        snprintf(verdict, sizeof verdict, e.droit ? "droit_manquant" : "%d", e.code);
        statut = e.code == -32601 ? 404 : e.code == 403 ? 403 : e.code == -32603 ? 500 : 400;
    } else {
        if (cJSON_HasObjectItem(resultat, "resultType"))
            strcpy(verdict, "demande");
        else
            cJSON_AddStringToObject(resultat, "resultType", "complete");
        if (cJSON_IsTrue(cJSON_GetObjectItem(resultat, "isError")))
            strcpy(verdict, "erreur_outil");
        cJSON_AddItemToObject(resultat, "_meta", cJSON_Parse("{\"" P "serverInfo\":{\"name\":\"supervision\",\"version\":\"1.0.0\"}}"));
        cJSON_AddItemToObject(r, "result", resultat);
    }
    auditer(message, qui, verdict, debut);
    *reponse = r;
    return statut;
}

/* Rend NULL si le JSON est mauvais, ou suivi d'autre chose. */
static cJSON *analyser(const char *octets, size_t n)
{
    const char *fin = NULL;
    cJSON *m = memchr(octets, '\0', n) ? NULL : cJSON_ParseWithLengthOpts(octets, n, &fin, false);
    while (m && fin < octets + n && strchr(" \t\r\n", *fin))
        fin++;
    if (m && fin != octets + n) {
        cJSON_Delete(m);
        m = NULL;
    }
    return m;
}

static cJSON *erreur_simple(int code, const char *message)
{
    cJSON *r = cJSON_CreateObject(), *e;
    cJSON_AddStringToObject(r, "jsonrpc", "2.0");
    e = cJSON_AddObjectToObject(r, "error");
    cJSON_AddNumberToObject(e, "code", code);
    cJSON_AddStringToObject(e, "message", message);
    return r;
}

static void stdio(void)
{
    struct identite qui = {"local", ""};               /* Pas de jeton : le poste a lancé ce programme. */
    snprintf(qui.droits, sizeof qui.droits, "%s", reglage("DROITS", "lire"));
    char *ligne = NULL;
    size_t place = 0;
    for (ssize_t n; (n = getline(&ligne, &place, stdin)) > 0;) {
        cJSON *message = analyser(ligne, (size_t)n), *reponse = NULL;
        if (message)
            traiter(message, &qui, &reponse);
        else
            reponse = erreur_simple(-32700, "JSON illisible");
        if (reponse) {
            char *brut = exiger(cJSON_PrintUnformatted(reponse));
            printf("%s\n", brut);
            fflush(stdout);
            free(brut);
        }
        cJSON_Delete(message);
        cJSON_Delete(reponse);
    }
    free(ligne);
}

/* ---- Le transport HTTP : une connexion, une demande, un fil ---- */

struct demande {
    char *octets, *corps, methode[8], chemin[128];     /* « octets » : ce qui est reçu, en-têtes compris. */
    size_t recus, taille;
};

struct reponse {
    int statut;
    cJSON *corps;
    char *entetes;
};

/* La valeur de l'en-tête, à libérer, ou NULL. La casse du nom est ignorée. */
static char *entete(const struct demande *d, const char *nom)
{
    const size_t n = strlen(nom);
    for (const char *l = strstr(d->octets, "\r\n"); l; l = strstr(l + 2, "\r\n")) {
        const char *v = l + 2;
        if (strncasecmp(v, nom, n) != 0 || v[n] != ':')
            continue;
        v += n + 1;
        v += strspn(v, " \t");
        size_t longueur = strcspn(v, "\r\n");
        while (longueur && strchr(" \t", v[longueur - 1]))
            longueur--;
        return exiger(strndup(v, longueur));
    }
    return NULL;
}

/* Lit jusqu'à la ligne vide. Des en-têtes sans fin ne rempliront pas la mémoire. */
static bool lire_entetes(int fd, struct demande *d)
{
    d->octets = exiger(malloc(ENTETES_MAX + 1));
    char *fin = NULL;
    while (!fin) {
        const ssize_t n = d->recus < ENTETES_MAX ? recv(fd, d->octets + d->recus, ENTETES_MAX - d->recus, 0) : 0;
        if (n <= 0)
            return false;
        d->recus += (size_t)n;
        d->octets[d->recus] = '\0';
        fin = strstr(d->octets, "\r\n\r\n");
    }
    fin[2] = '\0';                                     /* Les en-têtes sont désormais un texte à part. */
    d->corps = fin + 4;
    return sscanf(d->octets, "%7s %127s", d->methode, d->chemin) == 2;
}

/* Rend le corps complet, à libérer, ou NULL si la connexion s'arrête. */
static char *lire_corps(int fd, const struct demande *d)
{
    size_t la = d->recus - (size_t)(d->corps - d->octets);
    if (la > d->taille)
        la = d->taille;
    char *corps = exiger(malloc(d->taille + 1));
    memcpy(corps, d->corps, la);
    while (la < d->taille) {
        const ssize_t n = recv(fd, corps + la, d->taille - la, 0);
        if (n <= 0) {
            free(corps);
            return NULL;
        }
        la += (size_t)n;
    }
    return corps;
}

static char *entete_mcp(char *v)                       /* Prend possession de v. */
{
    const size_t n = v ? strlen(v) : 0;
    if (n < 11 || strncmp(v, "=?base64?", 9) != 0 || strcmp(v + n - 2, "?=") != 0)
        return v;
    size_t taille;
    char *clair = (char *)deb64(v + 9, n - 11, &taille);
    free(v);
    return clair;
}

/* L'en-tête sert aux intermédiaires, le corps sert au serveur : ils doivent dire la même chose. */
static char *ecart(const cJSON *message, const struct demande *d)
{
    const char *methode = texte_de(message, "method");
    if (!methode || !cJSON_HasObjectItem(message, "id") || egal(methode, "initialize"))
        return NULL;
    const cJSON *params = cJSON_GetObjectItemCaseSensitive(message, "params");
    const char *source = egal(methode, "tools/call") || egal(methode, "prompts/get") ? "name" : egal(methode, "resources/read") ? "uri" : "";
    const char *noms[] = {"MCP-Protocol-Version", "Mcp-Method", "Mcp-Name"};
    const char *valeurs[] = {texte_de(cJSON_GetObjectItemCaseSensitive(params, "_meta"), P "protocolVersion"), methode, texte_de(params, source)};
    char *faute = NULL;
    for (int i = 0; i < 3 && !faute; i++) {
        char *recu = entete(d, noms[i]);
        if (i == 2)
            recu = entete_mcp(recu);
        if (valeurs[i] && !egal(valeurs[i], recu))
            faute = composer("l'en-tête %s manque ou contredit le corps", noms[i]);
        free(recu);
    }
    return faute;
}

/* RFC 6750 et 9728 : le refus dit où obtenir un jeton, et avec quels droits. */
static char *defi(const char *droits, const char *erreur)
{
    const char *ressource = reglage("RESSOURCE", ""), *hote = strstr(ressource, "//");
    const int racine = hote ? (int)(hote + 2 - ressource + (long)strcspn(hote + 2, "/")) : 0;
    char *fin = erreur ? composer(", error=\"%s\"", erreur) : composer("%s", "");
    char *d = composer("WWW-Authenticate: Bearer resource_metadata=\"%.*s" DESCRIPTION "\", scope=\"%s\"%s\r\n", racine, ressource, droits, fin);
    free(fin);
    return d;
}

static bool identifier(const char *autorisation, struct identite *qui)
{
    if (!autorisation || strncasecmp(autorisation, "Bearer ", 7) != 0)
        return false;
    cJSON *c = ouvrir(autorisation + 7, reglage("SECRET_JETONS", ""));
    const char *nom = texte_de(c, "sub"), *droits = texte_de(c, "scope");
    const bool valable = nom && strlen(nom) < sizeof qui->nom && (!droits || strlen(droits) < sizeof qui->droits)
                         && egal(texte_de(c, "iss"), reglage("EMETTEUR", NULL)) && egal(texte_de(c, "aud"), reglage("RESSOURCE", NULL));
    if (valable) {                                     /* Un jeton destiné à un autre service ne vaut rien ici. */
        strcpy(qui->nom, nom);
        strcpy(qui->droits, droits ? droits : "");
    }
    cJSON_Delete(c);
    return valable;
}

/* Les droits déjà obtenus, plus celui qui manque, dans l'ordre alphabétique. */
static char *droits_a_demander(const struct identite *qui, const char *manque)
{
    char copie[DROITS_MAX], *mots[DROITS_MAX / 2 + 1], *suite = NULL, *liste = composer("%s", "");
    size_t n = 0;
    strcpy(copie, qui->droits);
    for (char *m = strtok_r(copie, " ", &suite); m; m = strtok_r(NULL, " ", &suite))
        mots[n++] = m;
    mots[n++] = (char *)manque;
    qsort(mots, n, sizeof *mots, par_nom);
    for (size_t i = 0; i < n; i++) {
        char *plus = composer("%s%s%s", liste, i ? " " : "", mots[i]);
        free(liste);
        liste = plus;
    }
    return liste;
}

static struct reponse mcp(int fd, struct demande *d, const struct identite *qui)
{
    char *longueur = entete(d, "Content-Length");
    const bool chiffres = longueur && *longueur && strlen(longueur) < 12 && strspn(longueur, "0123456789") == strlen(longueur);
    d->taille = chiffres ? (size_t)strtoull(longueur, NULL, 10) : 0;
    free(longueur);
    if (!chiffres || d->taille > OCTETS_MAX)
        return (struct reponse){.statut = chiffres ? 413 : 411};
    char *corps = lire_corps(fd, d);
    if (!corps)
        return (struct reponse){0};
    cJSON *message = analyser(corps, d->taille);
    free(corps);
    if (!message)
        return (struct reponse){.statut = 400, .corps = erreur_simple(-32700, "JSON illisible")};
    struct reponse r = {0};
    char *faute = ecart(message, d);
    if (faute) {
        r = (struct reponse){.statut = 400, .corps = erreur_simple(-32020, faute)};
        cJSON_AddItemToObject(r.corps, "id", cJSON_Duplicate(cJSON_GetObjectItem(message, "id"), true));
        free(faute);
    } else {
        r.statut = traiter(message, qui, &r.corps);
        if (r.statut == 403) {
            char *droits = droits_a_demander(qui, texte_de(cJSON_GetObjectItem(cJSON_GetObjectItem(r.corps, "error"), "data"), "droit"));
            r.entetes = defi(droits, "insufficient_scope");
            free(droits);
        }
    }
    cJSON_Delete(message);
    return r;
}

static struct reponse repondre_http(int fd, struct demande *d)
{
    if (!lire_entetes(fd, d))
        return (struct reponse){0};
    if (egal(d->methode, "GET") && egal(d->chemin, DESCRIPTION)) {
        cJSON *o = cJSON_Parse("{\"scopes_supported\":[\"lire\"],\"bearer_methods_supported\":[\"header\"]}");
        cJSON_AddStringToObject(o, "resource", reglage("RESSOURCE", ""));
        cJSON_AddItemToArray(cJSON_AddArrayToObject(o, "authorization_servers"), cJSON_CreateString(reglage("EMETTEUR", "")));
        return (struct reponse){.statut = 200, .corps = o};
    }
    if (!egal(d->chemin, "/mcp"))
        return (struct reponse){.statut = 404};
    if (!egal(d->methode, "POST"))
        return (struct reponse){.statut = 405, .entetes = composer("Allow: POST\r\n")};
    char *origine = entete(d, "Origin");
    const bool hostile = origine && !contient(reglage("ORIGINES", ""), origine, ',');
    free(origine);
    if (hostile)                                       /* Une page web hostile, dans le navigateur d'un collègue. */
        return (struct reponse){.statut = 403};
    struct identite qui;
    char *autorisation = entete(d, "Authorization");
    const bool connu = identifier(autorisation, &qui);
    struct reponse r = {.statut = 401, .entetes = connu ? NULL : defi("lire", autorisation ? "invalid_token" : NULL)};
    free(autorisation);
    return connu ? mcp(fd, d, &qui) : r;
}

static void envoyer(int fd, const char *octets, size_t n)
{
    for (ssize_t fait; n && (fait = send(fd, octets, n, MSG_NOSIGNAL)) > 0; octets += fait)
        n -= (size_t)fait;
}

static void *servir(void *argument)
{
    const int fd = *(int *)argument;
    free(argument);
    const struct timeval delai = {.tv_sec = 10};
    setsockopt(fd, SOL_SOCKET, SO_RCVTIMEO, &delai, sizeof delai);
    struct demande d = {0};
    struct reponse r = repondre_http(fd, &d);
    if (r.statut) {
        char *corps = r.corps ? exiger(cJSON_PrintUnformatted(r.corps)) : composer("%s", "");
        char *tout = composer("HTTP/1.1 %d X\r\n%s%sContent-Length: %zu\r\nConnection: close\r\n\r\n%s", r.statut, r.entetes ? r.entetes : "",
                              *corps ? "Content-Type: application/json\r\n" : "", strlen(corps), corps);
        envoyer(fd, tout, strlen(tout));
        free(corps), free(tout);
    }
    cJSON_Delete(r.corps);
    free(r.entetes), free(d.octets);
    close(fd);
    return NULL;
}

int main(int argc, char **argv)
{
    if (argc != 3 || strcmp(argv[1], "http") != 0) {
        stdio();
        return 0;
    }
    const int ecoute = socket(AF_INET, SOCK_STREAM, 0), oui = 1;
    setsockopt(ecoute, SOL_SOCKET, SO_REUSEADDR, &oui, sizeof oui);
    struct sockaddr_in a = {.sin_family = AF_INET, .sin_port = htons((uint16_t)strtoul(argv[2], NULL, 10))};
    if (inet_pton(AF_INET, reglage("ADRESSE", "127.0.0.1"), &a.sin_addr) != 1 || bind(ecoute, (struct sockaddr *)&a, sizeof a) != 0 || listen(ecoute, 64) != 0) {
        perror("écoute");
        return 1;
    }
    fputs("prêt\n", stderr);
    pthread_attr_t detache;
    pthread_attr_init(&detache);
    pthread_attr_setdetachstate(&detache, PTHREAD_CREATE_DETACHED);
    for (;;) {
        const int fd = accept(ecoute, NULL, NULL);
        if (fd < 0)
            continue;
        int *copie = exiger(malloc(sizeof *copie));
        *copie = fd;
        pthread_t fil;
        if (pthread_create(&fil, &detache, servir, copie) != 0) {
            free(copie);
            close(fd);
        }
    }
}
