/* Le superviseur : il découvre les agents, répartit, attend, rassemble. */
#define _GNU_SOURCE
#include "equipe.h"

#include <pthread.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

enum { AGENTS_MAX = 32, SERVICES_MAX = 64 };

/* Un agent découvert. « carte » garde en vie les textes vers lesquels pointent les autres champs. */
struct agent { const char *base, *nom, *url; cJSON *carte; };

struct travail { const char *service; cJSON *rapport; char raison[256]; };

static struct agent agents[AGENTS_MAX];
static struct travail travaux[SERVICES_MAX];
static int nombre_agents, nombre_travaux;
static const cJSON *demande;
static double fin;
static cJSON *suivi;
static long long jetons;
static pthread_mutex_t verrou = PTHREAD_MUTEX_INITIALIZER; /* Protège le suivi et les jetons. */

static double maintenant(void)
{
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return (double)t.tv_sec + (double)t.tv_nsec / 1e9;
}

static void noter(const char *service, const char *agent, const char *resultat, double debut)
{
    cJSON *fait = cJSON_CreateObject();
    if (service)
        cJSON_AddStringToObject(fait, "service", service);
    cJSON_AddStringToObject(fait, "agent", agent);
    cJSON_AddStringToObject(fait, "resultat", resultat);
    if (service)
        cJSON_AddNumberToObject(fait, "ms", (double)(long long)((maintenant() - debut) * 1000));
    pthread_mutex_lock(&verrou);
    cJSON_AddItemToArray(suivi, fait);
    pthread_mutex_unlock(&verrou);
}

/* Lance n fils et attend la fin de tous. */
static void tous(int n, void *(*faire)(void *), void *premier, size_t pas)
{
    pthread_t fils[SERVICES_MAX];
    for (int i = 0; i < n; i++)
        if (pthread_create(&fils[i], NULL, faire, (char *)premier + (size_t)i * pas))
            abort();
    for (int i = 0; i < n; i++)
        pthread_join(fils[i], NULL);
}

static bool meme_machine(const char *a, const char *b)
{
    const char *x = strstr(a, "://"), *y = strstr(b, "://");
    if (!x || !y)
        return false;
    size_t n = (size_t)(x + 3 - a) + strcspn(x + 3, "/?#"), m = (size_t)(y + 3 - b) + strcspn(y + 3, "/?#");
    return n == m && !strncmp(a, b, n);
}

/* Une carte est un texte écrit par un autre : on la contrôle. */
static void *decouvrir(void *contexte)
{
    struct agent *a = contexte;
    char url[1024];
    const cJSON *i;
    snprintf(url, sizeof url, "%s/.well-known/agent-card.json", a->base);
    long code = appeler_http(url, NULL, NULL, 5, NULL, &a->carte);
    cJSON_ArrayForEach(i, champ(a->carte, "supportedInterfaces")) if (code == 200 && !a->url && !strcmp(chaine(i, "protocolBinding"), "JSONRPC") && !strcmp(chaine(i, "protocolVersion"), VERSION))
        a->url = chaine(i, "url");
    const char *refus = !code ? "agent injoignable" : !a->url ? "aucune interface JSON-RPC 1.0" : !meme_machine(a->url, a->base) ? "la carte désigne une autre machine" : NULL;
    if (refus) { /* Sans ce contrôle, notre jeton partirait chez un inconnu. */
        noter(NULL, a->base, refus, 0);
        a->url = NULL;
    }
    a->nom = chaine(a->carte, "name");
    return NULL;
}

static bool sait(const struct agent *a, const char *service)
{
    const cJSON *s, *t;
    cJSON_ArrayForEach(s, champ(a->carte, "skills")) cJSON_ArrayForEach(t, champ(s, "tags")) if (cJSON_IsString(t) && !strncmp(t->valuestring, "service:", 8) && !strcmp(t->valuestring + 8, service)) return true;
    return false;
}

/* Rend le résultat, à libérer. Sinon NULL ; « raison » reste vide si l'agent est injoignable. Prend possession de « params ». */
static cJSON *appeler(const char *url, const char *methode, cJSON *params, char raison[256])
{
    char autorisation[1024];
    cJSON *corps = cJSON_CreateObject(), *recu;
    snprintf(autorisation, sizeof autorisation, "Authorization: Bearer %s", reglage("JETON", ""));
    cJSON_AddStringToObject(corps, "jsonrpc", "2.0");
    cJSON_AddNumberToObject(corps, "id", 1);
    cJSON_AddStringToObject(corps, "method", methode);
    cJSON_AddItemToObject(corps, "params", params);
    long code = appeler_http(url, corps, (const char *const[2]){autorisation, "A2A-Version: " VERSION}, 10, NULL, &recu);
    cJSON *resultat = cJSON_DetachItemFromObjectCaseSensitive(recu, "result");
    *raison = '\0';
    if (code && (code != 200 || !resultat)) {
        const char *message = chaine(champ(recu, "error"), "message");
        snprintf(raison, 256, *message ? "%s" : "statut %.0s%ld", message, code);
        cJSON_Delete(resultat);
        resultat = NULL;
    }
    cJSON_Delete(recu);
    cJSON_Delete(corps);
    return resultat;
}

static cJSON *preparer(const char *service)
{
    char id[UUID];
    identifiant(id);
    cJSON *params = cJSON_CreateObject(), *m = cJSON_AddObjectToObject(params, "message"), *part = cJSON_CreateObject();
    cJSON_AddStringToObject(m, "messageId", id);
    cJSON_AddStringToObject(m, "role", "ROLE_USER");
    cJSON_AddItemToArray(cJSON_AddArrayToObject(m, "parts"), part);
    cJSON_AddStringToObject(cJSON_AddObjectToObject(part, "data"), "service", service);
    cJSON_AddStringToObject(part, "mediaType", "application/json");
    cJSON_AddItemToArray(cJSON_AddArrayToObject(cJSON_AddObjectToObject(m, "metadata"), "trajet"), cJSON_CreateString(reglage("NOM", "superviseur")));
    cJSON_AddTrueToObject(cJSON_AddObjectToObject(params, "configuration"), "returnImmediately");
    return params;
}

static cJSON *designer(const char *id)
{
    cJSON *params = cJSON_CreateObject();
    cJSON_AddStringToObject(params, "id", id);
    return params;
}

/* Rend le rapport, à libérer, ou NULL avec la raison. */
static cJSON *deleguer(const struct agent *a, const char *service, char raison[256])
{
    static const char *const ARRETS = "TASK_STATE_COMPLETED TASK_STATE_FAILED TASK_STATE_CANCELED TASK_STATE_REJECTED TASK_STATE_INPUT_REQUIRED TASK_STATE_AUTH_REQUIRED";
    cJSON *params = preparer(service), *tache = appeler(a->url, "SendMessage", cJSON_Duplicate(params, true), raison);
    if (!tache && !*raison) /* Même messageId au second essai : la tâche n'existera pas deux fois. */
        tache = appeler(a->url, "SendMessage", cJSON_Duplicate(params, true), raison);
    cJSON_Delete(params);
    cJSON *dedans = cJSON_DetachItemFromObjectCaseSensitive(tache, "task");
    cJSON_Delete(tache);
    tache = dedans;
    double attente = 0.05;
    while (tache && *chaine(champ(tache, "status"), "state") && !strstr(ARRETS, chaine(champ(tache, "status"), "state"))) {
        cJSON *suite = designer(chaine(tache, "id"));
        cJSON_Delete(tache);
        if (maintenant() >= fin) {
            cJSON_Delete(appeler(a->url, "CancelTask", suite, raison));
            snprintf(raison, 256, "délai dépassé, tâche annulée");
            return NULL;
        }
        nanosleep(&(struct timespec){(time_t)attente, (long)((attente - (double)(time_t)attente) * 1e9)}, NULL);
        attente = attente * 1.5 < 1 ? attente * 1.5 : 1;
        tache = appeler(a->url, "GetTask", suite, raison);
    }
    const cJSON *statut = champ(tache, "status"), *artefact = cJSON_GetArrayItem(champ(tache, "artifacts"), 0), *cout = champ(champ(artefact, "metadata"), "jetons");
    cJSON *rapport = NULL;
    if (tache && strcmp(chaine(statut, "state"), "TASK_STATE_COMPLETED")) {
        const char *texte = chaine(cJSON_GetArrayItem(champ(champ(statut, "message"), "parts"), 0), "text");
        snprintf(raison, 256, "%s", *texte ? texte : chaine(statut, "state"));
    } else if (tache) {
        rapport = cJSON_Duplicate(champ(cJSON_GetArrayItem(champ(artefact, "parts"), 0), "data"), true);
        pthread_mutex_lock(&verrou);
        jetons += cJSON_IsNumber(cout) ? (long long)cout->valuedouble : 0;
        pthread_mutex_unlock(&verrou);
    }
    cJSON_Delete(tache);
    return rapport;
}

/* Essaie chaque agent capable, l'un après l'autre. */
static void *confier(void *contexte)
{
    struct travail *w = contexte;
    snprintf(w->raison, sizeof w->raison, "aucun agent ne connaît ce service");
    for (int i = 0; i < nombre_agents; i++) {
        const struct agent *a = &agents[i];
        if (!a->url || !sait(a, w->service))
            continue;
        double debut = maintenant();
        w->rapport = deleguer(a, w->service, w->raison);
        if (!w->rapport && !*w->raison)
            snprintf(w->raison, sizeof w->raison, "agent injoignable");
        if (w->rapport && strcmp(chaine(w->rapport, "service"), w->service)) {
            snprintf(w->raison, sizeof w->raison, "rapport d'un autre service");
            cJSON_Delete(w->rapport);
            w->rapport = NULL;
        }
        noter(w->service, a->nom, w->rapport ? "rapport reçu" : w->raison, debut);
        if (w->rapport || maintenant() >= fin)
            break;
    }
    return NULL;
}

static int comparer(const void *a, const void *b) { return strcmp(((const struct travail *)a)->service, ((const struct travail *)b)->service); }

static void demander_un_service(const char *service)
{
    if (nombre_travaux < SERVICES_MAX)
        travaux[nombre_travaux++] = (struct travail){.service = service};
}

/* Choisit parmi les services connus, avec l'aide du modèle. Un plan vide ou perdu : on examine tout. */
static void planifier(void)
{
    const cJSON *s, *t;
    for (int i = 0; i < nombre_agents; i++)
        cJSON_ArrayForEach(s, champ(agents[i].url ? agents[i].carte : NULL, "skills")) cJSON_ArrayForEach(t, champ(s, "tags"))
        {
            bool deja = !cJSON_IsString(t) || strncmp(t->valuestring, "service:", 8);
            for (int k = 0; !deja && k < nombre_travaux; k++)
                deja = !strcmp(travaux[k].service, t->valuestring + 8);
            if (!deja)
                demander_un_service(t->valuestring + 8);
        }
    if (!nombre_travaux)
        return;
    qsort(travaux, (size_t)nombre_travaux, sizeof *travaux, comparer);
    cJSON *schema = cJSON_Parse("{\"type\": \"object\", \"additionalProperties\": false, \"required\": [\"services\"], \"properties\": {\"services\": {\"type\": \"array\", \"items\": {\"type\": \"string\"}}}}");
    cJSON *permis = cJSON_AddArrayToObject(champ(champ(champ(schema, "properties"), "services"), "items"), "enum");
    struct texte question = {0};
    ajouter(&question, "Services : ");
    for (int i = 0; i < nombre_travaux; i++) {
        ajouter(&question, "%s%s", i ? ", " : "", travaux[i].service);
        cJSON_AddItemToArray(permis, cJSON_CreateString(travaux[i].service));
    }
    ajouter(&question, "\nDemande : %s", chaine(demande, "demande"));
    const char *raison;
    cJSON *plan = modele(chaine(consignes(), "plan"), question.texte, schema, NULL, &jetons, &raison);
    int choisis = 0;
    for (int i = 0; i < nombre_travaux; i++) {
        bool voulu = false;
        cJSON_ArrayForEach(s, champ(plan, "services")) voulu = voulu || (cJSON_IsString(s) && !strcmp(s->valuestring, travaux[i].service));
        if (voulu) { /* Les choisis passent devant ; l'ordre alphabétique est conservé. */
            struct travail w = travaux[i];
            memmove(&travaux[choisis + 1], &travaux[choisis], (size_t)(i - choisis) * sizeof w);
            travaux[choisis++] = w;
        }
    }
    nombre_travaux = choisis ? choisis : nombre_travaux;
    cJSON_Delete(plan);
    cJSON_Delete(schema);
    free(question.texte);
}

static char *rediger(const char *premiere)
{
    struct texte faits = {0}, sans = {0}, reponse = {0};
    ajouter(&sans, "%s", "");
    ajouter(&faits, "%s", "");
    int trouves = 0;
    for (int i = 0; i < nombre_travaux; i++) { /* Déjà triés par nom. */
        const struct travail *w = &travaux[i];
        const char *heure = chaine(w->rapport, "heure");
        if (w->rapport)
            ajouter(&faits, "%s%s : %s%s%s", trouves++ ? "\n" : "", w->service, chaine(w->rapport, "cause"), *heure ? " depuis " : "", heure);
        else
            ajouter(&sans, "%s%s", *sans.texte ? ", " : "Sans rapport : ", w->service);
    }
    if (*sans.texte)
        ajouter(&sans, ".");
    if (trouves) { /* Sinon, rien à résumer : un modèle inventerait. */
        struct texte question = {0};
        const char *raison, *libre = chaine(demande, "demande");
        ajouter(&question, "Demande : %s\nRapports :\n%s\nPremière panne : %s\n%s", *libre ? libre : "bilan de la nuit", faits.texte, premiere ? premiere : "aucune", sans.texte);
        cJSON *texte = modele(chaine(consignes(), "synthese"), question.texte, NULL, NULL, &jetons, &raison);
        const char *redige = texte ? texte->valuestring : faits.texte; /* Sans modèle, les faits suffisent. */
        redige += strspn(redige, " \n\t");
        size_t n = strlen(redige);
        while (n && strchr(" \n\t", redige[n - 1]))
            n--;
        ajouter(&reponse, "%.*s%s", (int)n, redige, n && *sans.texte ? " " : "");
        cJSON_Delete(texte);
        free(question.texte);
    }
    ajouter(&reponse, "%s", sans.texte); /* Le manque est écrit par le programme : le modèle pourrait l'oublier. */
    free(sans.texte);
    free(faits.texte);
    return reponse.texte;
}

static cJSON *conduire(void)
{
    cJSON *bases = json_env("AGENTS"), *r = cJSON_CreateObject();
    const cJSON *x, *delai = champ(demande, "delai"), *voulus = champ(demande, "services");
    fin = maintenant() + (cJSON_IsNumber(delai) ? delai->valuedouble : 60);
    nombre_agents = nombre_travaux = 0;
    jetons = 0;
    suivi = cJSON_CreateArray();
    cJSON_ArrayForEach(x, bases) if (cJSON_IsString(x) && nombre_agents < AGENTS_MAX) agents[nombre_agents++] = (struct agent){.base = x->valuestring};
    tous(nombre_agents, decouvrir, agents, sizeof *agents);
    cJSON_ArrayForEach(x, voulus) if (cJSON_IsString(x)) demander_un_service(x->valuestring);
    if (!nombre_travaux)
        planifier();
    tous(nombre_travaux, confier, travaux, sizeof *travaux);
    qsort(travaux, (size_t)nombre_travaux, sizeof *travaux, comparer);
    cJSON *rapports = cJSON_CreateObject(), *manquants = cJSON_CreateObject();
    const char *premiere = NULL, *plus_tot = "";
    int recus = 0;
    for (int i = 0; i < nombre_travaux; i++) {
        const struct travail *w = &travaux[i];
        const char *cause = chaine(w->rapport, "cause"), *heure = chaine(w->rapport, "heure");
        recus += w->rapport != NULL;
        if (!w->rapport)
            cJSON_AddStringToObject(manquants, w->service, w->raison);
        else if (strcmp(cause, "aucune") && strcmp(cause, "dependance") && (!premiere || strcmp(heure, plus_tot) < 0)) { /* Comparer des heures n'est pas un travail de modèle. */
            premiere = w->service;
            plus_tot = heure;
        }
    }
    char *reponse = rediger(premiere);
    cJSON_AddStringToObject(r, "etat", !recus ? "echec" : recus < nombre_travaux ? "partiel" : "complet");
    cJSON_AddItemToObject(r, "premiere", premiere ? cJSON_CreateString(premiere) : cJSON_CreateNull());
    for (int i = 0; i < nombre_travaux; i++) /* L'arbre JSON devient propriétaire des rapports : plus rien n'y touche ensuite. */
        if (travaux[i].rapport)
            cJSON_AddItemToObject(rapports, travaux[i].service, travaux[i].rapport);
    cJSON_AddItemToObject(r, "rapports", rapports);
    cJSON_AddItemToObject(r, "manquants", manquants);
    cJSON_AddStringToObject(r, "reponse", reponse);
    cJSON_AddNumberToObject(r, "jetons", (double)jetons);
    cJSON_AddItemToObject(r, "suivi", suivi);
    free(reponse);
    for (int i = 0; i < nombre_agents; i++)
        cJSON_Delete(agents[i].carte);
    cJSON_Delete(bases);
    return r;
}

int superviseur(void)
{
    char *ligne = NULL;
    size_t place = 0;
    while (getline(&ligne, &place, stdin) > 0) {
        cJSON *lue = cJSON_Parse(ligne);
        if (!cJSON_IsObject(lue)) {
            fputs("demande illisible\n", stderr);
        } else {
            demande = lue;
            cJSON *r = conduire();
            char *texte = cJSON_PrintUnformatted(r);
            puts(texte);
            fflush(stdout);
            free(texte);
            cJSON_Delete(r);
        }
        cJSON_Delete(lue);
    }
    free(ligne);
    return 0;
}
