/* Banc de mesure d'un serveur de modèles : temps du premier jeton et débit. */
#define _POSIX_C_SOURCE 200809L
#include <cjson/cJSON.h>
#include <curl/curl.h>
#include <limits.h>
#include <math.h>
#include <pthread.h>
#include <stdatomic.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

struct mesure {
    char echec[16]; /* Vide si la mesure compte. */
    double ttft_ms, debit, jetons; /* debit vaut NAN quand il n'a pas de sens. */
};

/* Ce que l'on sait du flux en cours de lecture. */
struct flux {
    CURL *client;
    char *ligne;
    size_t longueur, capacite;
    double premier, dernier, jetons;
    bool fini, illisible;
};

struct travail {
    const char *url, *corps;
    long delai_ms;
    int passages;
    atomic_int suivant; /* Les fils se partagent les numéros : aucun verrou n'est nécessaire. */
    struct mesure *mesures;
};

static double maintenant(void)
{
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t); /* L'heure du système, elle, peut reculer. */
    return (double)t.tv_sec + (double)t.tv_nsec / 1e9;
}

static const cJSON *champ(const cJSON *objet, const char *nom)
{
    return cJSON_GetObjectItemCaseSensitive(objet, nom);
}

static bool rempli(const cJSON *delta, const char *nom)
{
    const char *texte = cJSON_GetStringValue(champ(delta, nom));
    return texte && *texte;
}

static void lire_ligne(struct flux *f)
{
    if (strncmp(f->ligne, "data:", 5))
        return;
    const char *donnee = f->ligne + 5 + strspn(f->ligne + 5, " ");
    if (!strncmp(donnee, "[DONE]", 6)) {
        f->fini = true;
        return;
    }
    cJSON *bloc = cJSON_Parse(donnee);
    f->illisible = !bloc;
    const cJSON *jetons = champ(champ(bloc, "usage"), "completion_tokens"), *choix;
    if (cJSON_IsNumber(jetons))
        f->jetons = jetons->valuedouble;
    cJSON_ArrayForEach(choix, champ(bloc, "choices")) {
        const cJSON *delta = champ(choix, "delta"); /* Le premier bloc ne porte souvent que le rôle. */
        if (rempli(delta, "content") || rempli(delta, "reasoning_content") || rempli(delta, "reasoning")) {
            f->dernier = maintenant();
            if (f->premier == 0)
                f->premier = f->dernier;
        }
    }
    cJSON_Delete(bloc);
}

/* curl livre des paquets sans rapport avec les lignes : on les recolle. Rendre 0 arrête la lecture. */
static size_t recevoir(char *octets, size_t unite, size_t nombre, void *contexte)
{
    struct flux *f = contexte;
    long code = 0;
    curl_easy_getinfo(f->client, CURLINFO_RESPONSE_CODE, &code);
    if (code != 200)
        return unite * nombre;
    for (size_t i = 0; i < unite * nombre; i++) {
        if (f->longueur + 1 >= f->capacite) {
            size_t capacite = f->capacite ? f->capacite * 2 : 1024;
            char *plus = realloc(f->ligne, capacite);
            if (!plus)
                return 0;
            f->ligne = plus;
            f->capacite = capacite;
        }
        if (octets[i] != '\n') {
            f->ligne[f->longueur++] = octets[i];
            continue;
        }
        f->ligne[f->longueur] = '\0';
        f->longueur = 0;
        lire_ligne(f);
        if (f->fini || f->illisible)
            return 0;
    }
    return unite * nombre;
}

static struct mesure mesurer(const struct travail *t)
{
    struct mesure m = {.debit = NAN};
    struct flux f = {.client = curl_easy_init()};
    struct curl_slist *entetes = curl_slist_append(NULL, "Content-Type: application/json");
    curl_easy_setopt(f.client, CURLOPT_URL, t->url);
    curl_easy_setopt(f.client, CURLOPT_POSTFIELDS, t->corps);
    curl_easy_setopt(f.client, CURLOPT_HTTPHEADER, entetes);
    curl_easy_setopt(f.client, CURLOPT_TIMEOUT_MS, t->delai_ms);
    curl_easy_setopt(f.client, CURLOPT_NOSIGNAL, 1L); /* Obligatoire avec plusieurs fils. */
    curl_easy_setopt(f.client, CURLOPT_WRITEFUNCTION, recevoir);
    curl_easy_setopt(f.client, CURLOPT_WRITEDATA, &f);
    double debut = maintenant();
    CURLcode issue = curl_easy_perform(f.client);
    long code = 0;
    curl_easy_getinfo(f.client, CURLINFO_RESPONSE_CODE, &code);

    if (issue == CURLE_OPERATION_TIMEDOUT)
        strcpy(m.echec, "delai");
    else if (code && code != 200)
        snprintf(m.echec, sizeof m.echec, "http_%ld", code);
    else if (!f.fini) /* Le flux s'est vidé sans jamais montrer [DONE]. */
        strcpy(m.echec, "coupure");
    else if (f.premier == 0 || f.jetons <= 0)
        strcpy(m.echec, "vide");
    else {
        double ecriture = f.dernier - f.premier;
        m.ttft_ms = (f.premier - debut) * 1000;
        m.jetons = f.jetons;
        if (f.jetons > 1 && ecriture > 0)
            m.debit = (f.jetons - 1) / ecriture;
    }
    curl_slist_free_all(entetes);
    curl_easy_cleanup(f.client);
    free(f.ligne);
    return m;
}

static void *client(void *contexte)
{
    struct travail *t = contexte;
    for (int i; (i = atomic_fetch_add(&t->suivant, 1)) < t->passages;)
        t->mesures[i] = mesurer(t); /* Chaque fil écrit dans sa propre case. */
    return NULL;
}

static int comparer(const void *a, const void *b)
{
    double x = *(const double *)a, y = *(const double *)b;
    return (x > y) - (x < y);
}

static cJSON *resumer(double *valeurs, int n)
{
    if (!n)
        return cJSON_CreateNull();
    qsort(valeurs, (size_t)n, sizeof *valeurs, comparer);
    cJSON *r = cJSON_CreateObject();
    cJSON_AddNumberToObject(r, "mediane", (valeurs[(n - 1) / 2] + valeurs[n / 2]) / 2);
    cJSON_AddNumberToObject(r, "min", valeurs[0]);
    cJSON_AddNumberToObject(r, "max", valeurs[n - 1]);
    return r;
}

/* Rend le nombre de mesures réussies. */
static int banc(struct travail *t, int simultanees, cJSON *resultat)
{
    pthread_t *fils = calloc((size_t)simultanees, sizeof *fils);
    double *ttft = calloc((size_t)t->passages, sizeof *ttft), *debits = calloc((size_t)t->passages, sizeof *debits);
    t->mesures = calloc((size_t)t->passages, sizeof *t->mesures);
    if (!fils || !ttft || !debits || !t->mesures)
        exit(1);
    int lances = 0, reussies = 0, avec_debit = 0;
    double debut = maintenant(), jetons = 0;
    while (lances < simultanees && !pthread_create(&fils[lances], NULL, client, t))
        lances++;
    if (!lances)
        client(t);
    for (int i = 0; i < lances; i++)
        pthread_join(fils[i], NULL);
    double duree = maintenant() - debut;

    cJSON *echecs = cJSON_CreateObject();
    for (int i = 0; i < t->passages; i++) {
        const struct mesure *m = &t->mesures[i];
        if (*m->echec) {
            cJSON *compte = cJSON_GetObjectItemCaseSensitive(echecs, m->echec);
            if (compte)
                cJSON_SetNumberValue(compte, compte->valuedouble + 1);
            else
                cJSON_AddNumberToObject(echecs, m->echec, 1);
            continue;
        }
        ttft[reussies++] = m->ttft_ms;
        jetons += m->jetons;
        if (!isnan(m->debit))
            debits[avec_debit++] = m->debit;
    }
    cJSON_AddNumberToObject(resultat, "reussies", reussies);
    cJSON_AddItemToObject(resultat, "echecs", echecs);
    cJSON_AddItemToObject(resultat, "ttft_ms", resumer(ttft, reussies));
    cJSON_AddItemToObject(resultat, "debit", resumer(debits, avec_debit));
    cJSON_AddNumberToObject(resultat, "debit_total", jetons / duree);
    free(fils);
    free(ttft);
    free(debits);
    free(t->mesures);
    return reussies;
}

static bool entier(const cJSON *d, const char *nom, int minimum, int *valeur)
{
    const cJSON *n = champ(d, nom);
    if (!cJSON_IsNumber(n) || n->valuedouble != floor(n->valuedouble) || n->valuedouble < minimum || n->valuedouble > 100000)
        return false;
    *valeur = (int)n->valuedouble;
    return true;
}

static char *corps_json(const cJSON *d, int max_jetons)
{
    cJSON *corps = cJSON_CreateObject();
    cJSON_AddStringToObject(corps, "model", cJSON_GetStringValue(champ(d, "modele")));
    cJSON_AddNumberToObject(corps, "max_tokens", max_jetons);
    cJSON_AddNumberToObject(corps, "temperature", 0);
    cJSON_AddTrueToObject(corps, "stream");
    cJSON_AddTrueToObject(cJSON_AddObjectToObject(corps, "stream_options"), "include_usage");
    cJSON *message = cJSON_CreateObject();
    cJSON_AddStringToObject(message, "role", "user");
    cJSON_AddStringToObject(message, "content", cJSON_GetStringValue(champ(d, "prompt")));
    cJSON_AddItemToArray(cJSON_AddArrayToObject(corps, "messages"), message);
    char *texte = cJSON_PrintUnformatted(corps);
    cJSON_Delete(corps);
    return texte;
}

int main(void)
{
    static char texte[1 << 20];
    size_t longueur = fread(texte, 1, sizeof texte - 1, stdin);
    texte[longueur] = '\0';
    cJSON *d = cJSON_ParseWithOpts(texte, NULL, true);
    const char *base = getenv("LLM_BASE_URL");
    int passages, simultanees, chauffe, max_jetons;
    if (!base || !entier(d, "passages", 1, &passages) || !entier(d, "simultanees", 1, &simultanees) || !entier(d, "chauffe", 0, &chauffe)
        || !entier(d, "max_jetons", 1, &max_jetons) || !cJSON_IsString(champ(d, "modele")) || !cJSON_IsString(champ(d, "prompt"))) {
        fputs("demande invalide\n", stderr);
        cJSON_Delete(d);
        return 2;
    }
    size_t racine = strlen(base);
    while (racine && base[racine - 1] == '/')
        racine--;
    char url[1024];
    snprintf(url, sizeof url, "%.*s/chat/completions", (int)racine, base);
    const cJSON *delai = champ(d, "delai_s");
    char *corps = corps_json(d, max_jetons);
    curl_global_init(CURL_GLOBAL_DEFAULT); /* Avant de créer le moindre fil. */
    struct travail t = {.url = url, .corps = corps, .passages = passages, .delai_ms = cJSON_IsNumber(delai) ? (long)(delai->valuedouble * 1000) : 120000};
    for (int i = 0; i < chauffe; i++)
        mesurer(&t); /* Jamais comptée, même ratée. */
    cJSON *resultat = cJSON_CreateObject();
    int reussies = banc(&t, simultanees < passages ? simultanees : passages, resultat);
    char *rendu = cJSON_PrintUnformatted(resultat);
    puts(rendu);
    free(rendu);
    free(corps);
    cJSON_Delete(resultat);
    cJSON_Delete(d);
    curl_global_cleanup();
    return reussies ? 0 : 1;
}
