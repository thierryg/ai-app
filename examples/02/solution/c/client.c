/* Client résilient : délai, reprise avec attente dispersée, disjoncteur et concurrence limitée. */
#define _POSIX_C_SOURCE 200809L
#include <cjson/cJSON.h>
#include <curl/curl.h>
#include <errno.h>
#include <limits.h>
#include <pthread.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>

#define ATTENTE_MAXIMALE 5000.0

enum resultat { REUSSIE, ECHOUEE, REFUSEE };

/* Tout l'état partagé entre threads, protégé par un seul verrou. */
static struct {
    pthread_mutex_t verrou;
    int suivant, tentatives, bilan[3];
    int echecs;
    bool ouvert, essai;
    double depuis;
} partage = {.verrou = PTHREAD_MUTEX_INITIALIZER};

/* Réglages, écrits avant le lancement des threads puis seulement lus. */
static struct {
    char adresse[2048], autorisation[1024];
    const char *modele;
    int nombre, delai, essais, attente, seuil, repos, intervalle;
    double debut;
} reglages;

static double maintenant(void) /* En millisecondes, sur une horloge qui ne recule jamais. */
{
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return (double)t.tv_sec * 1000 + (double)t.tv_nsec / 1e6;
}

static void dormir(double ms)
{
    if (ms <= 0)
        return;
    struct timespec t = {.tv_sec = (time_t)(ms / 1000)};
    t.tv_nsec = (long)((ms - (double)t.tv_sec * 1000) * 1e6);
    while (nanosleep(&t, &t) == -1 && errno == EINTR)
        ; /* Un signal a interrompu l'attente : on dort le temps restant. */
}

static bool lire_entier(const char *texte, int *valeur)
{
    char *fin;
    if (!texte || !*texte)
        return false;
    errno = 0;
    long n = strtol(texte, &fin, 10);
    if (errno || *fin || n < 0 || n > INT_MAX)
        return false;
    *valeur = (int)n;
    return true;
}

static int reglage(const char *nom, int defaut)
{
    lire_entier(getenv(nom), &defaut);
    return defaut;
}

static bool disjoncteur_autoriser(void)
{
    pthread_mutex_lock(&partage.verrou);
    bool permis = !partage.ouvert;
    if (partage.ouvert && !partage.essai && maintenant() - partage.depuis >= reglages.repos)
        permis = partage.essai = true;
    if (permis)
        partage.tentatives++;
    pthread_mutex_unlock(&partage.verrou);
    return permis;
}

static void disjoncteur_signaler(bool succes)
{
    pthread_mutex_lock(&partage.verrou);
    if (succes) {
        partage.echecs = 0;
        partage.ouvert = false;
    } else {
        partage.echecs++;
        if (partage.essai || (!partage.ouvert && partage.echecs >= reglages.seuil)) {
            partage.ouvert = true;
            partage.depuis = maintenant();
        }
    }
    partage.essai = false;
    pthread_mutex_unlock(&partage.verrou);
}

static size_t ignorer(char *bloc, size_t taille, size_t nombre, void *contexte)
{
    (void)bloc;
    (void)contexte;
    return taille * nombre;
}

static char *construire_corps(const char *question)
{
    char *texte = NULL;
    cJSON *racine = cJSON_CreateObject();
    cJSON *messages = cJSON_AddArrayToObject(racine, "messages");
    cJSON *message = cJSON_CreateObject();
    if (cJSON_AddItemToArray(messages, message) && cJSON_AddStringToObject(racine, "model", reglages.modele) &&
        cJSON_AddStringToObject(message, "role", "user") && cJSON_AddStringToObject(message, "content", question))
        texte = cJSON_PrintUnformatted(racine);
    cJSON_Delete(racine);
    return texte;
}

/* Un seul essai. Renvoie 0 si le serveur n'a pas répondu. */
static long appeler(CURL *client, const char *corps, double *minimum)
{
    long code = 0;
    curl_off_t secondes = 0;
    struct curl_slist *entetes = curl_slist_append(NULL, "Content-Type: application/json");
    if (*reglages.autorisation)
        entetes = curl_slist_append(entetes, reglages.autorisation);
    curl_easy_setopt(client, CURLOPT_URL, reglages.adresse);
    curl_easy_setopt(client, CURLOPT_HTTPHEADER, entetes);
    curl_easy_setopt(client, CURLOPT_POSTFIELDS, corps);
    curl_easy_setopt(client, CURLOPT_WRITEFUNCTION, ignorer);
    curl_easy_setopt(client, CURLOPT_TIMEOUT_MS, (long)reglages.delai);
    curl_easy_setopt(client, CURLOPT_NOSIGNAL, 1L); /* Indispensable avec plusieurs threads. */
    if (curl_easy_perform(client) == CURLE_OK) {
        curl_easy_getinfo(client, CURLINFO_RESPONSE_CODE, &code);
        curl_easy_getinfo(client, CURLINFO_RETRY_AFTER, &secondes);
    }
    curl_slist_free_all(entetes);
    *minimum = (double)secondes * 1000;
    return code;
}

static enum resultat demander(CURL *client, const char *corps, unsigned *graine)
{
    double plein = reglages.attente;
    for (int essai = 1;; essai++, plein *= 2) {
        double minimum;
        if (!disjoncteur_autoriser())
            return REFUSEE;
        long code = appeler(client, corps, &minimum);
        bool passagere = code == 0 || code == 429 || code >= 500;
        disjoncteur_signaler(!passagere);
        if (code == 200)
            return REUSSIE;
        if (!passagere || essai >= reglages.essais)
            return ECHOUEE;
        double borne = plein < ATTENTE_MAXIMALE ? plein : ATTENTE_MAXIMALE;
        double dispersee = borne * (0.5 + 0.5 * rand_r(graine) / RAND_MAX);
        dormir(dispersee > minimum ? dispersee : minimum);
    }
}

static void *ouvrier(void *argument)
{
    unsigned graine = (unsigned)(maintenant() * 1000) ^ (unsigned)(size_t)argument;
    CURL *client = curl_easy_init(); /* Un descripteur par thread, jamais partagé. */
    for (;;) {
        pthread_mutex_lock(&partage.verrou);
        int rang = partage.suivant < reglages.nombre ? partage.suivant++ : -1;
        pthread_mutex_unlock(&partage.verrou);
        if (rang < 0)
            break;
        dormir(reglages.debut + (double)rang * reglages.intervalle - maintenant());
        char question[32];
        snprintf(question, sizeof question, "requête %d", rang + 1);
        char *corps = construire_corps(question);
        enum resultat r = client && corps ? demander(client, corps, &graine) : ECHOUEE;
        free(corps);
        pthread_mutex_lock(&partage.verrou);
        partage.bilan[r]++;
        pthread_mutex_unlock(&partage.verrou);
    }
    curl_easy_cleanup(client);
    return NULL;
}

int main(int argc, char **argv)
{
    const char *base = getenv("LLM_BASE_URL"), *cle = getenv("LLM_API_KEY"), *modele = getenv("LLM_MODEL");
    if (argc != 2 || !lire_entier(argv[1], &reglages.nombre) || reglages.nombre < 1 || !base || !*base) {
        fprintf(stderr, "erreur : usage : LLM_BASE_URL=http://hôte/v1 client nombre\n");
        return 2;
    }
    if (snprintf(reglages.adresse, sizeof reglages.adresse, "%s/chat/completions", base) >=
            (int)sizeof reglages.adresse ||
        (cle && *cle &&
         snprintf(reglages.autorisation, sizeof reglages.autorisation, "Authorization: Bearer %s", cle) >=
             (int)sizeof reglages.autorisation)) {
        fprintf(stderr, "erreur : adresse ou clé trop longue\n");
        return 2;
    }
    reglages.modele = modele && *modele ? modele : "faux-llm-1";
    reglages.delai = reglage("DELAI_MS", 10000);
    reglages.essais = reglage("ESSAIS", 3);
    reglages.attente = reglage("ATTENTE_MS", 100);
    reglages.seuil = reglage("SEUIL", 5);
    reglages.repos = reglage("REPOS_MS", 1000);
    reglages.intervalle = reglage("INTERVALLE_MS", 0);
    int concurrence = reglage("CONCURRENCE", 4), lances = 0;

    curl_global_init(CURL_GLOBAL_DEFAULT);
    reglages.debut = maintenant();
    pthread_t *threads = calloc((size_t)concurrence, sizeof *threads);
    while (threads && lances < concurrence &&
           pthread_create(&threads[lances], NULL, ouvrier, (void *)(size_t)(lances + 1)) == 0)
        lances++;
    for (int i = 0; i < lances; i++)
        pthread_join(threads[i], NULL);
    free(threads);
    curl_global_cleanup();
    printf("reussies=%d echouees=%d refusees=%d tentatives=%d\n", partage.bilan[REUSSIE], partage.bilan[ECHOUEE],
           partage.bilan[REFUSEE], partage.tentatives);
    return partage.bilan[REUSSIE] == reglages.nombre ? 0 : 1;
}
