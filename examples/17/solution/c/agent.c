/* Le spécialiste : un serveur A2A qui lit des journaux. */
#define _GNU_SOURCE
#include "equipe.h"
#include "http.h"

#include <ctype.h>
#include <dirent.h>
#include <fcntl.h>
#include <limits.h>
#include <openssl/evp.h>
#include <pthread.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <time.h>

enum { RELAIS_MAX = 3, GARDEES = 500, SERVICES_MAX = 64 };

enum etat { SOUMISE, EN_COURS, QUESTION, FINIE, RATEE, ANNULEE, REFUSEE };
static const char *const NOMS[] = {"TASK_STATE_SUBMITTED", "TASK_STATE_WORKING", "TASK_STATE_INPUT_REQUIRED", "TASK_STATE_COMPLETED", "TASK_STATE_FAILED", "TASK_STATE_CANCELED", "TASK_STATE_REJECTED"};

struct tache {
    struct tache *suivante;
    char id[UUID], *qui, *contexte, *texte, date[32];
    enum etat etat;
    long long numero;
    cJSON *artefact;
    atomic_bool arret; /* Vrai : l'appel au modèle doit être coupé. */
    int tenue;         /* Nombre de fils qui la regardent encore. On ne libère qu'à zéro. */
};

/* Le même message, renvoyé après une coupure, doit retrouver la même tâche. */
struct recu {
    struct recu *suivant;
    char *qui, *numero;
    struct tache *tache;
};

static struct tache *taches; /* De la plus ancienne à la plus récente. */
static struct recu *recus;
static int nombre, places;
static pthread_mutex_t verrou = PTHREAD_MUTEX_INITIALIZER; /* Protège tout ce qui précède. */
static pthread_cond_t change = PTHREAD_COND_INITIALIZER;
static char adresse[1024];
static const char *nom;
static cJSON *jetons_connus;

/* ---- Les journaux ---- */

struct journaux { int n; char *noms[SERVICES_MAX]; };

static int comparer(const void *a, const void *b) { return strcmp(*(char *const *)a, *(char *const *)b); }

static struct journaux lister_journaux(void)
{
    struct journaux j = {0};
    DIR *d = opendir(reglage("JOURNAUX", "."));
    for (struct dirent *f; d && j.n < SERVICES_MAX && (f = readdir(d));) {
        const char *fin = strrchr(f->d_name, '.');
        struct stat s;
        if (fin && fin != f->d_name && !strcmp(fin, ".log") && !fstatat(dirfd(d), f->d_name, &s, AT_SYMLINK_NOFOLLOW) && S_ISREG(s.st_mode))
            j.noms[j.n++] = strndup(f->d_name, (size_t)(fin - f->d_name));
    }
    if (d)
        closedir(d);
    qsort(j.noms, (size_t)j.n, sizeof *j.noms, comparer);
    return j;
}

static bool connu(const struct journaux *j, const char *service)
{
    for (int i = 0; i < j->n; i++)
        if (!strcmp(j->noms[i], service))
            return true;
    return false;
}

static void liberer_journaux(struct journaux *j)
{
    for (int i = 0; i < j->n; i++)
        free(j->noms[i]);
}

static struct texte enumerer(const struct journaux *j, const char *debut)
{
    struct texte t = {0};
    ajouter(&t, "%s", debut);
    for (int i = 0; i < j->n; i++)
        ajouter(&t, "%s%s", i ? ", " : "", j->noms[i]);
    return t;
}

/* ---- Une tâche. Toutes ces fonctions s'appellent verrou pris. ---- */

static void passer(struct tache *t, enum etat etat, const char *texte)
{
    struct timespec h;
    struct tm d;
    clock_gettime(CLOCK_REALTIME, &h);
    gmtime_r(&h.tv_sec, &d);
    size_t n = strftime(t->date, sizeof t->date, "%Y-%m-%dT%H:%M:%S", &d);
    snprintf(t->date + n, sizeof t->date - n, ".%03dZ", (int)(h.tv_nsec / 1000000));
    t->numero = (long long)h.tv_sec * 1000000000 + h.tv_nsec;
    t->etat = etat;
    free(t->texte);
    t->texte = texte ? strdup(texte) : NULL;
}

static cJSON *vue(const struct tache *t, bool artefacts)
{
    cJSON *v = cJSON_CreateObject();
    cJSON_AddStringToObject(v, "id", t->id);
    cJSON_AddStringToObject(v, "contextId", t->contexte);
    cJSON *statut = cJSON_AddObjectToObject(v, "status");
    cJSON_AddStringToObject(statut, "state", NOMS[t->etat]);
    cJSON_AddStringToObject(statut, "timestamp", t->date);
    if (t->texte) {
        char id[UUID];
        identifiant(id);
        cJSON *m = cJSON_AddObjectToObject(statut, "message"), *part = cJSON_CreateObject();
        cJSON_AddStringToObject(m, "messageId", id);
        cJSON_AddStringToObject(m, "role", "ROLE_AGENT");
        cJSON_AddStringToObject(m, "taskId", t->id);
        cJSON_AddStringToObject(m, "contextId", t->contexte);
        cJSON_AddStringToObject(part, "text", t->texte);
        cJSON_AddItemToArray(cJSON_AddArrayToObject(m, "parts"), part);
    }
    if (artefacts && t->artefact)
        cJSON_AddItemToArray(cJSON_AddArrayToObject(v, "artifacts"), cJSON_Duplicate(t->artefact, true)); /* Une copie : la vue sort du verrou. */
    return v;
}

static void oublier(void)
{
    for (struct tache **p = &taches; *p && nombre > GARDEES;) {
        struct tache *t = *p;
        if (t->etat < FINIE || t->tenue) {
            p = &t->suivante;
            continue;
        }
        for (struct recu **r = &recus; *r;) {
            struct recu *x = *r;
            if (x->tache != t) {
                r = &x->suivant;
                continue;
            }
            *r = x->suivant;
            free(x->qui);
            free(x->numero);
            free(x);
        }
        *p = t->suivante;
        nombre--;
        cJSON_Delete(t->artefact);
        free(t->qui);
        free(t->contexte);
        free(t->texte);
        free(t);
    }
}

/* ---- Le travail ---- */

struct travail { struct tache *tache; char *service; };

static cJSON *rapport(const char *service, const char *cause, const char *preuve)
{
    cJSON *r = cJSON_CreateObject();
    cJSON_AddStringToObject(r, "service", service);
    cJSON_AddStringToObject(r, "cause", cause);
    cJSON_AddItemToObject(r, "heure", preuve ? cJSON_CreateString("") : cJSON_CreateNull());
    cJSON_AddItemToObject(r, "preuve", preuve ? cJSON_CreateString(preuve) : cJSON_CreateNull());
    if (preuve) {
        char heure[64];
        snprintf(heure, sizeof heure, "%.*s", (int)strcspn(preuve, " "), preuve);
        cJSON_SetValuestring(champ(r, "heure"), heure);
    }
    return r;
}

/* La ligne numéro n, à libérer, ou NULL si elle n'existe pas. */
static char *ligne(const char *journal, long long n)
{
    for (const char *l = journal; *l; l += strcspn(l, "\n") + 1)
        if (--n == 0)
            return strndup(l, strcspn(l, "\n"));
    return NULL;
}

static cJSON *enqueter(const char *service, atomic_bool *arret, long long *jetons, const char **raison)
{
    char chemin[PATH_MAX], remarque[96] = "", *preuve;
    struct texte journal = {0}, numerote = {0};
    snprintf(chemin, sizeof chemin, "%s/%s.log", reglage("JOURNAUX", "."), service);
    FILE *f = fopen(chemin, "r");
    char *l = NULL;
    size_t place = 0;
    int total = 0;
    ajouter(&journal, "%s", "");
    ajouter(&numerote, "%s", "");
    while (f && getline(&l, &place, f) >= 0) {
        l[strcspn(l, "\r\n")] = '\0';
        ajouter(&journal, "%s\n", l);
        ajouter(&numerote, "%d| %s\n", ++total, l);
    }
    free(l);
    if (f)
        fclose(f);
    cJSON *resultat = NULL;
    for (int essai = 0; essai < 2 && !resultat; essai++) {
        struct texte question = {0};
        ajouter(&question, "### %s\n%s\nQuelle est la cause ?%s", service, numerote.texte, remarque);
        cJSON *r = modele(chaine(consignes(), "lecteur"), question.texte, champ(consignes(), "schema_rapport"), arret, jetons, raison);
        free(question.texte);
        const char *cause = chaine(r, "cause");
        const cJSON *numero = champ(r, "ligne");
        if (!r || !*cause) {
            cJSON_Delete(r);
            break;
        }
        *raison = "aucune preuve : la ligne citée n'existe pas";
        if (!strcmp(cause, "aucune")) {
            resultat = rapport(service, cause, NULL);
        } else if ((preuve = ligne(journal.texte, cJSON_IsNumber(numero) ? (long long)numero->valuedouble : 0))) {
            resultat = rapport(service, cause, preuve); /* Le modèle montre une ligne, le programme la recopie : rien ne s'invente. */
            free(preuve);
        }
        snprintf(remarque, sizeof remarque, " Le numéro de ligne va de 1 à %d.", total);
        cJSON_Delete(r);
    }
    free(journal.texte);
    free(numerote.texte);
    return resultat;
}

static void *travailler(void *contexte)
{
    struct travail *w = contexte;
    struct tache *t = w->tache;
    pthread_mutex_lock(&verrou);
    while (t->etat == SOUMISE && !places) /* Attendre une place libre, sauf si l'on nous annule entre-temps. */
        pthread_cond_wait(&change, &verrou);
    if (t->etat == SOUMISE) {
        places--;
        passer(t, EN_COURS, NULL);
        pthread_cond_broadcast(&change);
        pthread_mutex_unlock(&verrou); /* Le verrou n'est jamais gardé pendant l'appel au modèle. */
        long long jetons = 0;
        const char *raison = "";
        cJSON *r = enqueter(w->service, &t->arret, &jetons, &raison);
        pthread_mutex_lock(&verrou);
        places++;
        if (t->etat == EN_COURS && r) {
            cJSON *part = cJSON_CreateObject();
            t->artefact = cJSON_CreateObject();
            cJSON_AddStringToObject(t->artefact, "artifactId", "rapport");
            cJSON_AddStringToObject(t->artefact, "name", "rapport");
            cJSON_AddItemToArray(cJSON_AddArrayToObject(t->artefact, "parts"), part);
            cJSON_AddItemToObject(part, "data", r);
            cJSON_AddStringToObject(part, "mediaType", "application/json");
            cJSON_AddNumberToObject(cJSON_AddObjectToObject(t->artefact, "metadata"), "jetons", (double)jetons);
            passer(t, FINIE, NULL);
        } else { /* Annulée pendant le travail : le résultat arrive trop tard, on le jette. */
            cJSON_Delete(r);
            if (t->etat == EN_COURS)
                passer(t, RATEE, raison);
        }
    }
    t->tenue--;
    pthread_cond_broadcast(&change);
    pthread_mutex_unlock(&verrou);
    free(w->service);
    free(w);
    return NULL;
}

/* ---- Le protocole : chaque fonction rend le résultat, ou NULL et remplit l'erreur. ---- */

static void *echouer(cJSON **e, int code, const char *message, const char *raison, const char *fautif)
{
    *e = cJSON_CreateObject();
    cJSON_AddNumberToObject(*e, "code", code);
    cJSON_AddStringToObject(*e, "message", message);
    if (raison || fautif) {
        cJSON *d = cJSON_CreateObject();
        cJSON_AddItemToArray(cJSON_AddArrayToObject(*e, "data"), d);
        cJSON_AddStringToObject(d, "@type", raison ? "type.googleapis.com/google.rpc.ErrorInfo" : "type.googleapis.com/google.rpc.BadRequest");
        if (raison) {
            cJSON_AddStringToObject(d, "reason", raison);
            cJSON_AddStringToObject(d, "domain", "a2a-protocol.org");
        } else {
            cJSON *v = cJSON_CreateObject();
            cJSON_AddItemToArray(cJSON_AddArrayToObject(d, "fieldViolations"), v);
            cJSON_AddStringToObject(v, "field", fautif);
            cJSON_AddStringToObject(v, "description", message);
        }
    }
    return NULL;
}

static struct tache *mienne(const cJSON *params, const char *cle, const char *qui, cJSON **e)
{
    for (struct tache *t = taches; t; t = t->suivante)
        if (!strcmp(t->id, chaine(params, cle)) && !strcmp(t->qui, qui))
            return t;
    return echouer(e, -32001, "tâche inconnue", "TASK_NOT_FOUND", NULL); /* « Pas à vous » et « n'existe pas » : la même réponse. */
}

/* Le service demandé, à libérer : dans une donnée, ou nommé une seule fois dans le texte. */
static char *choisir(const cJSON *parts, const struct journaux *connus)
{
    const cJSON *p;
    struct texte t = {0};
    char *reste, *choix = NULL;
    cJSON_ArrayForEach(p, parts)
    {
        if (champ(champ(p, "data"), "service")) {
            free(t.texte);
            return strdup(chaine(champ(p, "data"), "service"));
        }
        ajouter(&t, "%s ", chaine(p, "text"));
    }
    for (char *c = t.texte; *c; c++)
        *c = (char)tolower((unsigned char)*c);
    for (char *mot = strtok_r(t.texte, " \t\n.?,", &reste); mot; mot = strtok_r(NULL, " \t\n.?,", &reste)) {
        if (!connu(connus, mot) || (choix && !strcmp(choix, mot)))
            continue;
        if (choix) { /* Deux services nommés : on ne devine pas. */
            free(choix);
            choix = NULL;
            break;
        }
        choix = strdup(mot);
    }
    free(t.texte);
    return choix;
}

static void orienter(struct tache *t, const cJSON *m, const cJSON *parts)
{
    const cJSON *trajet = champ(champ(m, "metadata"), "trajet"), *etape;
    bool boucle = cJSON_GetArraySize(trajet) > RELAIS_MAX;
    struct texte chemin = {0};
    ajouter(&chemin, "boucle de délégation : ");
    cJSON_ArrayForEach(etape, trajet)
    {
        const char *x = cJSON_IsString(etape) ? etape->valuestring : "?";
        boucle = boucle || !strcmp(x, nom);
        ajouter(&chemin, "%s%s", etape->prev && etape != trajet->child ? " → " : "", x);
    }
    struct journaux connus = lister_journaux();
    char *service = choisir(parts, &connus);
    struct texte question = enumerer(&connus, "Quel service ? Je connais : "), refus = enumerer(&connus, "service inconnu. Je connais : ");
    if (boucle) { /* Je l'ai déjà eue en main : la reprendre serait tourner en rond. */
        passer(t, REFUSEE, chemin.texte);
    } else if (!service) {
        passer(t, QUESTION, question.texte);
    } else if (!connu(&connus, service)) {
        passer(t, REFUSEE, refus.texte);
    } else {
        struct travail *w = malloc(sizeof *w);
        pthread_t fil;
        *w = (struct travail){t, service};
        service = NULL; /* Le fil en devient propriétaire. */
        passer(t, SOUMISE, NULL);
        t->tenue++;
        if (pthread_create(&fil, NULL, travailler, w))
            abort();
        pthread_detach(fil);
    }
    pthread_cond_broadcast(&change);
    free(service);
    free(chemin.texte);
    free(question.texte);
    free(refus.texte);
    liberer_journaux(&connus);
}

static struct tache *accueillir(const cJSON *m, const cJSON *parts, const char *qui, cJSON **e)
{
    const char *contexte = chaine(m, "contextId");
    struct tache *t;
    if (*chaine(m, "taskId")) {
        if (!(t = mienne(m, "taskId", qui, e)))
            return NULL;
        if (*contexte && strcmp(contexte, t->contexte))
            return echouer(e, -32602, "contextId ne correspond pas à cette tâche", NULL, "message.contextId");
        if (t->etat != QUESTION)
            return echouer(e, -32004, "cette tâche n'attend pas de message", "UNSUPPORTED_OPERATION", NULL);
    } else {
        char neuf[UUID];
        identifiant(neuf);
        t = calloc(1, sizeof *t);
        identifiant(t->id);
        t->qui = strdup(qui);
        t->contexte = strdup(*contexte ? contexte : neuf);
        struct tache **p = &taches;
        while (*p)
            p = &(*p)->suivante;
        *p = t;
        nombre++;
    }
    orienter(t, m, parts);
    return t;
}

static cJSON *envoyer_message(const cJSON *params, const char *qui, cJSON **e)
{
    const cJSON *m = champ(params, "message"), *parts = champ(m, "parts"), *p;
    const char *numero = chaine(m, "messageId");
    if (!*numero)
        return echouer(e, -32602, "message.messageId est obligatoire", NULL, "message.messageId");
    if (strcmp(chaine(m, "role"), "ROLE_USER"))
        return echouer(e, -32602, "message.role doit valoir ROLE_USER", NULL, "message.role");
    bool bonnes = cJSON_IsArray(parts) && parts->child, fichier = false;
    cJSON_ArrayForEach(p, parts)
    {
        bonnes = bonnes && cJSON_IsObject(p) && p->child;
        fichier = fichier || champ(p, "raw") || champ(p, "url");
    }
    if (!bonnes)
        return echouer(e, -32602, "message.parts doit contenir au moins une partie", NULL, "message.parts");
    if (fichier)
        return echouer(e, -32005, "cet agent lit du texte et du JSON, pas des fichiers", "CONTENT_TYPE_NOT_SUPPORTED", NULL);
    struct tache *t = NULL;
    for (struct recu *r = recus; r && !t; r = r->suivant)
        if (!strcmp(r->qui, qui) && !strcmp(r->numero, numero))
            t = r->tache;
    if (!t) {
        if (!(t = accueillir(m, parts, qui, e)))
            return NULL;
        struct recu *r = malloc(sizeof *r);
        *r = (struct recu){recus, strdup(qui), strdup(numero), t};
        recus = r;
    }
    t->tenue++;
    oublier();
    while (!cJSON_IsTrue(champ(champ(params, "configuration"), "returnImmediately")) && t->etat < QUESTION)
        pthread_cond_wait(&change, &verrou);
    t->tenue--;
    cJSON *resultat = cJSON_CreateObject();
    cJSON_AddItemToObject(resultat, "task", vue(t, true));
    return resultat;
}

static cJSON *lire(const cJSON *params, const char *qui, cJSON **e)
{
    struct tache *t = mienne(params, "id", qui, e);
    return t ? vue(t, true) : NULL;
}

static cJSON *annuler(const cJSON *params, const char *qui, cJSON **e)
{
    struct tache *t = mienne(params, "id", qui, e);
    if (!t)
        return NULL;
    if (t->etat >= FINIE)
        return echouer(e, -32002, "cette tâche est terminée", "TASK_NOT_CANCELABLE", NULL);
    passer(t, ANNULEE, NULL);
    atomic_store(&t->arret, true); /* Couper l'appel au modèle : sinon il calcule, et se paie, pour rien. */
    pthread_cond_broadcast(&change);
    return vue(t, true);
}

static cJSON *lister(const cJSON *params, const char *qui, cJSON **e)
{
    const cJSON *voulue = champ(params, "pageSize");
    double taille = voulue ? (cJSON_IsNumber(voulue) ? voulue->valuedouble : 0) : 50;
    const char *jeton = chaine(params, "pageToken"), *contexte = chaine(params, "contextId"), *etat = chaine(params, "status");
    if (taille < 1 || taille > 100 || taille != (int)taille)
        return echouer(e, -32602, "pageSize va de 1 à 100", NULL, "pageSize");
    if (strspn(jeton, "0123456789") != strlen(jeton) || strlen(jeton) > 19)
        return echouer(e, -32602, "pageToken inconnu", NULL, "pageToken");
    long long limite = *jeton ? strtoll(jeton, NULL, 10) : LLONG_MAX;
    int total = 0, restantes = 0, page = 0;
    cJSON *resultat = cJSON_CreateObject(), *liste = cJSON_AddArrayToObject(resultat, "tasks");
    char suivante[24] = "";
    for (bool premier = true;; premier = false) { /* À chaque tour : la plus récente parmi celles qui restent. */
        const struct tache *choix = NULL;
        for (const struct tache *t = taches; t; t = t->suivante) {
            if (strcmp(t->qui, qui) || (*contexte && strcmp(contexte, t->contexte)) || (*etat && strcmp(etat, "TASK_STATE_UNSPECIFIED") && strcmp(etat, NOMS[t->etat])))
                continue;
            total += premier;
            if (t->numero >= limite)
                continue;
            restantes += premier;
            if (!choix || t->numero > choix->numero)
                choix = t;
        }
        if (!choix || page == (int)taille)
            break;
        cJSON_AddItemToArray(liste, vue(choix, cJSON_IsTrue(champ(params, "includeArtifacts"))));
        limite = choix->numero;
        page++;
    }
    if (restantes > page)
        snprintf(suivante, sizeof suivante, "%lld", limite);
    cJSON_AddNumberToObject(resultat, "totalSize", total);
    cJSON_AddNumberToObject(resultat, "pageSize", page);
    cJSON_AddStringToObject(resultat, "nextPageToken", suivante);
    return resultat;
}

static bool finit(const char *texte, const char *fin)
{
    size_t n = strlen(texte), k = strlen(fin);
    return n >= k && !strcmp(texte + n - k, fin);
}

static cJSON *faire(const cJSON *demande, const char *version, const char *qui, cJSON **e)
{
    static const struct { const char *nom; cJSON *(*faire)(const cJSON *, const char *, cJSON **); } METHODES[] = {
        {"SendMessage", envoyer_message}, {"GetTask", lire}, {"CancelTask", annuler}, {"ListTasks", lister}};
    const cJSON *params = champ(demande, "params");
    const char *methode = chaine(demande, "method");
    if (params && !cJSON_IsObject(params))
        return echouer(e, -32602, "params doit être un objet", NULL, NULL);
    if (strcmp(version, VERSION)) { /* Sans en-tête, la norme impose de lire « 0.3 ». */
        char message[160];
        snprintf(message, sizeof message, "version %.40s non prise en charge ; cet agent parle : " VERSION, *version ? version : "0.3");
        return echouer(e, -32009, message, "VERSION_NOT_SUPPORTED", NULL);
    }
    for (size_t i = 0; i < sizeof METHODES / sizeof *METHODES; i++)
        if (!strcmp(METHODES[i].nom, methode)) {
            pthread_mutex_lock(&verrou);
            cJSON *resultat = METHODES[i].faire(params, qui, e);
            pthread_mutex_unlock(&verrou);
            return resultat;
        }
    if (!strcmp(methode, "SendStreamingMessage") || !strcmp(methode, "SubscribeToTask") || !strcmp(methode, "GetExtendedAgentCard"))
        return echouer(e, -32004, "la carte de cet agent n'annonce pas cette capacité", "UNSUPPORTED_OPERATION", NULL);
    if (finit(methode, "TaskPushNotificationConfig") || finit(methode, "TaskPushNotificationConfigs"))
        return echouer(e, -32003, "cet agent n'envoie pas de notification", "PUSH_NOTIFICATION_NOT_SUPPORTED", NULL);
    return echouer(e, -32601, "méthode inconnue", NULL, NULL);
}

static cJSON *traiter_rpc(const char *corps, const char *version, const char *qui)
{
    cJSON *demande = cJSON_Parse(corps), *erreur = NULL, *resultat = NULL, *r = cJSON_CreateObject();
    const cJSON *id = champ(demande, "id");
    bool correcte = !strcmp(chaine(demande, "jsonrpc"), "2.0") && cJSON_IsString(champ(demande, "method")) &&
                    (cJSON_IsString(id) || (cJSON_IsNumber(id) && id->valuedouble == (double)(long long)id->valuedouble));
    if (!demande)
        echouer(&erreur, -32700, "JSON illisible", NULL, NULL);
    else if (!correcte)
        echouer(&erreur, -32600, "demande JSON-RPC attendue", NULL, NULL);
    else
        resultat = faire(demande, version, qui, &erreur);
    cJSON_AddStringToObject(r, "jsonrpc", "2.0");
    cJSON_AddItemToObject(r, "id", correcte ? cJSON_Duplicate(id, true) : cJSON_CreateNull());
    cJSON_AddItemToObject(r, resultat ? "result" : "error", resultat ? resultat : erreur);
    cJSON_Delete(demande);
    return r;
}

/* La carte, à partir d'un modèle : plus lisible que trente appels à cJSON. */
static char *carte(void)
{
    struct journaux j = lister_journaux();
    struct texte description = enumerer(&j, "Lit les journaux de : ");
    ajouter(&description, ". Rend la cause d'une panne, avec sa preuve. Ne répare rien.");
    cJSON *c = cJSON_Parse("{\"name\": \"\", \"description\": \"\", \"version\": \"1.0.0\", \"supportedInterfaces\": [{\"url\": \"\", \"protocolBinding\": \"JSONRPC\", \"protocolVersion\": \"" VERSION "\"}],"
                           "\"capabilities\": {\"streaming\": false, \"pushNotifications\": false}, \"defaultInputModes\": [\"application/json\", \"text/plain\"], \"defaultOutputModes\": [\"application/json\"],"
                           "\"securitySchemes\": {\"jeton\": {\"httpAuthSecurityScheme\": {\"scheme\": \"Bearer\"}}}, \"securityRequirements\": [{\"schemes\": {\"jeton\": {\"list\": []}}}],"
                           "\"skills\": [{\"id\": \"enqueter\", \"name\": \"Enquêter sur un service\", \"description\": \"Cherche la cause d'une panne dans un journal.\", \"tags\": [], \"examples\": []}]}");
    cJSON *competence = cJSON_GetArrayItem(champ(c, "skills"), 0);
    cJSON_SetValuestring(champ(c, "name"), nom);
    cJSON_SetValuestring(champ(c, "description"), description.texte);
    cJSON_SetValuestring(champ(cJSON_GetArrayItem(champ(c, "supportedInterfaces"), 0), "url"), adresse);
    for (int i = 0; i < j.n; i++) {
        struct texte t = {0};
        ajouter(&t, "service:%s", j.noms[i]);
        cJSON_AddItemToArray(champ(competence, "tags"), cJSON_CreateString(t.texte));
        free(t.texte);
    }
    if (j.n) {
        struct texte t = {0};
        ajouter(&t, "{\"service\": \"%s\"}", j.noms[0]);
        cJSON_AddItemToArray(champ(competence, "examples"), cJSON_CreateString(t.texte));
        free(t.texte);
    }
    char *texte = cJSON_PrintUnformatted(c);
    cJSON_Delete(c);
    free(description.texte);
    liberer_journaux(&j);
    return texte;
}

static void rendre(const struct requete *r, int code, const char *entetes, const char *texte)
{
    repondre(r, code, "application/json", entetes, texte, strlen(texte));
}

static void rendre_carte(const struct requete *r)
{
    char *texte = carte(), *connue = entete(r, "If-None-Match"), marque[24], entetes[96];
    unsigned char resume[EVP_MAX_MD_SIZE];
    EVP_Digest(texte, strlen(texte), resume, NULL, EVP_sha256(), NULL);
    int n = sprintf(marque, "\"");
    for (int i = 0; i < 8; i++)
        n += sprintf(marque + n, "%02x", resume[i]);
    sprintf(marque + n, "\"");
    snprintf(entetes, sizeof entetes, "Cache-Control: max-age=60\r\nETag: %s\r\n", marque);
    if (connue && !strcmp(connue, marque)) /* Le client a déjà cette version. */
        rendre(r, 304, "", "");
    else
        rendre(r, 200, entetes, texte);
    free(texte);
    free(connue);
}

static void traiter(struct requete *r)
{
    if (!strcmp(r->methode, "GET") && !strcmp(r->chemin, "/.well-known/agent-card.json")) { /* Publique : elle dit comment s'identifier, pas les secrets. */
        rendre_carte(r);
        return;
    }
    if (strcmp(r->methode, "POST") || strcmp(r->chemin, "/a2a")) {
        rendre(r, 404, "", "{\"erreur\": \"chemin inconnu\"}");
        return;
    }
    char *autorisation = entete(r, "Authorization"), *version = entete(r, "A2A-Version");
    const char *qui = autorisation && !strncasecmp(autorisation, "Bearer ", 7) ? chaine(jetons_connus, autorisation + 7) : "";
    if (!*qui) {
        rendre(r, 401, "WWW-Authenticate: Bearer\r\n", "{\"erreur\": \"jeton attendu\"}");
    } else if (!r->corps) {
        rendre(r, 413, "", "{\"erreur\": \"corps absent ou trop long\"}");
    } else {
        cJSON *reponse = traiter_rpc(r->corps, version ? version : "", qui);
        char *texte = cJSON_PrintUnformatted(reponse);
        rendre(r, 200, "", texte);
        free(texte);
        cJSON_Delete(reponse);
    }
    free(autorisation);
    free(version);
}

int agent(int port)
{
    nom = reglage("NOM", "superviseur");
    places = atoi(reglage("PLACES", "2"));
    jetons_connus = json_env("JETONS");
    snprintf(adresse, sizeof adresse, "http://127.0.0.1:%d/a2a", port);
    if (getenv("URL_PUBLIQUE"))
        snprintf(adresse, sizeof adresse, "%s", getenv("URL_PUBLIQUE"));
    servir(reglage("ADRESSE", "127.0.0.1"), port, OCTETS_MAX, NULL, traiter);
    return 1;
}
