// Un petit agent instrumenté : chaque réponse connaît sa trace et son coût. La télémétrie aide, elle ne gêne jamais.
#define _GNU_SOURCE
#include <cjson/cJSON.h>
#include <ctype.h>
#include <curl/curl.h>
#include <math.h>
#include <regex.h>
#include <stdarg.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/random.h>
#include <time.h>

#define AGENT "exploitation"
#define BORNES 14
#define SERIES 256
enum { INTERNE = 1, CLIENT = 3 };

static const char *LLM, *MODELE, *OUTILS, *FOURNISSEUR, *COLLECTEUR, *SERVICE;
static char INSTANCE[17]; // Deux agents du même nom ne mélangent pas leurs compteurs.
static bool CONTENU;
static double PRIX[3], ECHANTILLON, LENT_S, DUREES[BORNES];
static int TOURS, FILE_MAX;
static regex_t COURRIEL, TELEPHONE;

static void arreter(const char *raison)
{
    fprintf(stderr, "%s\n", raison);
    exit(2);
}

static void *reserver(void *ancien, size_t taille)
{
    void *p = realloc(ancien, taille);
    if (!p)
        arreter("mémoire épuisée");
    return p;
}

static const char *lire(const char *nom, const char *defaut)
{
    const char *v = getenv(nom);
    return v && *v ? v : defaut;
}

__attribute__((format(printf, 1, 2))) static char *composer(const char *format, ...)
{
    va_list suite;
    va_start(suite, format);
    char *texte;
    if (vasprintf(&texte, format, suite) < 0)
        arreter("mémoire épuisée");
    va_end(suite);
    return texte;
}

typedef struct {
    char *octets;
    size_t taille;
} Tampon;

static void ajouter(Tampon *t, const char *octets, size_t n)
{
    t->octets = reserver(t->octets, t->taille + n + 1);
    memcpy(t->octets + t->taille, octets, n);
    t->octets[t->taille += n] = 0;
}

// ---- HTTP ----

static size_t recevoir(char *octets, size_t un, size_t n, void *ou)
{
    ajouter(ou, octets, un * n);
    return un * n;
}

/// Rend NULL si tout va bien, ou la sorte d'échec. Peu de valeurs possibles : elle devient une étiquette de métrique.
static const char *poster(const char *url, const cJSON *corps, long delai, char *entete1, char *entete2, curl_write_callback lecteur, void *ou)
{
    static char code_texte[8];
    CURL *client = curl_easy_init();
    struct curl_slist *entetes = curl_slist_append(NULL, "Content-Type: application/json");
    if (entete1)
        entetes = curl_slist_append(entetes, entete1);
    if (entete2)
        entetes = curl_slist_append(entetes, entete2);
    char *envoi = corps ? cJSON_PrintUnformatted(corps) : NULL;
    curl_easy_setopt(client, CURLOPT_URL, url);
    curl_easy_setopt(client, CURLOPT_HTTPHEADER, entetes);
    if (envoi)
        curl_easy_setopt(client, CURLOPT_POSTFIELDS, envoi);
    curl_easy_setopt(client, CURLOPT_TIMEOUT, delai);
    curl_easy_setopt(client, CURLOPT_FAILONERROR, 1L);
    curl_easy_setopt(client, CURLOPT_WRITEFUNCTION, lecteur);
    curl_easy_setopt(client, CURLOPT_WRITEDATA, ou);
    CURLcode issue = curl_easy_perform(client);
    long code = 0;
    curl_easy_getinfo(client, CURLINFO_RESPONSE_CODE, &code);
    curl_slist_free_all(entetes);
    curl_easy_cleanup(client);
    cJSON_free(envoi);
    switch (issue) {
    case CURLE_OK: return NULL;
    case CURLE_HTTP_RETURNED_ERROR: snprintf(code_texte, sizeof code_texte, "%ld", code); return code_texte;
    case CURLE_OPERATION_TIMEDOUT: return "timeout";
    case CURLE_WRITE_ERROR: return "reponse"; // Notre propre lecteur a refusé la suite.
    default: return "connexion";
    }
}

// ---- Les données, au format OTLP ----

/// Les expressions POSIX ne regardent pas autour d'elles : pour un numéro, on vérifie les voisins à la main.
static char *remplacer(const char *texte, const regex_t *motif, const char *par, bool voisins)
{
    Tampon sortie = {0};
    ajouter(&sortie, "", 0);
    regmatch_t m;
    for (const char *p = texte;;) {
        if (regexec(motif, p, 1, &m, 0)) {
            ajouter(&sortie, p, strlen(p));
            return sortie.octets;
        }
        const char *debut = p + m.rm_so, *fin = p + m.rm_eo;
        bool colle = voisins && ((debut > texte && isdigit((unsigned char)debut[-1])) || isdigit((unsigned char)*fin));
        ajouter(&sortie, p, (size_t)(debut - p) + colle);
        if (!colle)
            ajouter(&sortie, par, strlen(par));
        p = colle ? debut + 1 : fin;
    }
}

static char *masquer(const char *texte)
{
    char *sans = remplacer(texte, &COURRIEL, "[courriel]", false);
    char *propre = remplacer(sans, &TELEPHONE, "[telephone]", true);
    free(sans);
    return propre;
}

static void nettoyer(cJSON *x)
{
    if (cJSON_IsString(x)) {
        char *propre = masquer(x->valuestring);
        cJSON_free(x->valuestring);
        x->valuestring = propre;
    }
    cJSON *v;
    cJSON_ArrayForEach(v, x) nettoyer(v); // Parcourt aussi les objets.
}

static cJSON *attributs(const cJSON *paires);

/// cJSON range tous les nombres dans un double. Un nom terminé par « ! » annonce un décimal, même s'il vaut 2.
static cJSON *valeur(const cJSON *x, bool decimal)
{
    cJSON *v = cJSON_CreateObject();
    if (cJSON_IsBool(x))
        cJSON_AddBoolToObject(v, "boolValue", cJSON_IsTrue(x));
    else if (cJSON_IsNumber(x) && !decimal && x->valuedouble == floor(x->valuedouble)) {
        char *entier = composer("%.0f", x->valuedouble); // Les entiers voyagent en texte.
        cJSON_AddStringToObject(v, "intValue", entier);
        free(entier);
    } else if (cJSON_IsNumber(x))
        cJSON_AddNumberToObject(v, "doubleValue", x->valuedouble);
    else if (cJSON_IsString(x))
        cJSON_AddStringToObject(v, "stringValue", x->valuestring);
    else if (cJSON_IsObject(x))
        cJSON_AddItemToObject(cJSON_AddObjectToObject(v, "kvlistValue"), "values", attributs(x));
    else if (cJSON_IsArray(x)) {
        cJSON *valeurs = cJSON_AddArrayToObject(cJSON_AddObjectToObject(v, "arrayValue"), "values"), *e;
        cJSON_ArrayForEach(e, x) cJSON_AddItemToArray(valeurs, valeur(e, false));
    }
    return v;
}

static cJSON *attributs(const cJSON *paires)
{
    cJSON *liste = cJSON_CreateArray(), *p;
    cJSON_ArrayForEach(p, paires)
    {
        size_t n = strlen(p->string);
        bool decimal = n && p->string[n - 1] == '!';
        char *nom = composer("%.*s", (int)(n - decimal), p->string);
        cJSON *a = cJSON_CreateObject();
        cJSON_AddStringToObject(a, "key", nom);
        cJSON_AddItemToObject(a, "value", valeur(p, decimal));
        cJSON_AddItemToArray(liste, a);
        free(nom);
    }
    return liste;
}

static void poser(cJSON *o, const char *nom, cJSON *v)
{
    cJSON_DeleteItemFromObjectCaseSensitive(o, nom);
    cJSON_AddItemToObject(o, nom, v);
}

static void poser_texte(cJSON *o, const char *nom, const char *v) { poser(o, nom, cJSON_CreateString(v)); }
static void poser_nombre(cJSON *o, const char *nom, double v) { poser(o, nom, cJSON_CreateNumber(v)); }

static void poser_date(cJSON *o, const char *nom, int64_t nanos)
{
    char texte[32];
    snprintf(texte, sizeof texte, "%lld", (long long)nanos);
    poser_texte(o, nom, texte);
}

static const char *texte_de(const cJSON *o, const char *nom)
{
    const cJSON *v = cJSON_GetObjectItemCaseSensitive(o, nom);
    return cJSON_IsString(v) ? v->valuestring : NULL;
}

static void hasard(char *hexa, size_t octets)
{
    unsigned char b[16];
    if (getrandom(b, octets, 0) != (ssize_t)octets)
        arreter("source de hasard indisponible");
    for (size_t i = 0; i < octets; i++)
        sprintf(hexa + 2 * i, "%02x", b[i]);
}

static int64_t lire_horloge(clockid_t laquelle)
{
    struct timespec t;
    clock_gettime(laquelle, &t);
    return t.tv_sec * 1000000000LL + t.tv_nsec;
}

typedef struct {
    char *nom, trace[33], id[17], parent[17];
    const char *erreur;
    int genre;
    int64_t debut, chrono, fin; // « debut » date le span, « chrono » mesure sa durée : l'horloge murale peut reculer.
    cJSON *a;
} Span;

static double ecoule(const Span *s) { return (double)(lire_horloge(CLOCK_MONOTONIC) - s->chrono) / 1e9; }

static double finir(Span *s, const char *erreur)
{
    double duree = ecoule(s);
    s->fin = s->debut + (int64_t)(duree * 1e9);
    s->erreur = erreur;
    if (erreur)
        poser_texte(s->a, "error.type", erreur);
    return duree;
}

static char *entete(const Span *s) { return composer("traceparent: 00-%s-%s-01", s->trace, s->id); }

static cJSON *otlp(const Span *s)
{
    cJSON *o = cJSON_CreateObject();
    poser_texte(o, "traceId", s->trace);
    poser_texte(o, "spanId", s->id);
    if (*s->parent)
        poser_texte(o, "parentSpanId", s->parent);
    poser_texte(o, "name", s->nom);
    poser_nombre(o, "kind", s->genre);
    poser_date(o, "startTimeUnixNano", s->debut);
    poser_date(o, "endTimeUnixNano", s->fin);
    poser(o, "attributes", attributs(s->a));
    cJSON *etat = cJSON_AddObjectToObject(o, "status");
    if (s->erreur)
        poser_nombre(etat, "code", 2);
    return o;
}

typedef struct {
    char nom[80], *cle;
    const char *unite;
    cJSON *etiquettes;
    long long cases[BORNES + 1];
    double total; // Le compte, le prix, ou la somme des durées.
} Serie;

// Accumule, puis envoie après chaque mission. Un collecteur absent coûte deux secondes au plus, jamais une mission.
static struct {
    int64_t debut;
    cJSON *spans, *journaux;
    int perdus, n;
    Serie series[SERIES];
} T;

/// Prend possession des étiquettes.
static Serie *serie(const char *nom, const char *unite, cJSON *etiquettes)
{
    char *cle = cJSON_PrintUnformatted(etiquettes);
    for (int i = 0; i < T.n; i++)
        if (!strcmp(T.series[i].nom, nom) && !strcmp(T.series[i].cle, cle)) {
            cJSON_free(cle);
            cJSON_Delete(etiquettes);
            return &T.series[i];
        }
    if (T.n == SERIES)
        arreter("trop de séries : une étiquette prend trop de valeurs");
    Serie *s = &T.series[T.n++];
    snprintf(s->nom, sizeof s->nom, "%s", nom);
    s->unite = unite, s->cle = cle, s->etiquettes = etiquettes;
    return s;
}

static void mesurer(const char *nom, double secondes, cJSON *etiquettes, const char *erreur)
{
    if (erreur)
        poser_texte(etiquettes, "error.type", erreur);
    Serie *s = serie(nom, "s", etiquettes);
    int c = 0;
    while (c < BORNES && secondes > DUREES[c]) // Une borne appartient à la case de gauche.
        c++;
    s->cases[c]++;
    s->total += secondes;
}

static int borner(cJSON *liste) // Mémoire bornée : on perd les plus anciens, et on le dit.
{
    int trop = cJSON_GetArraySize(liste) - FILE_MAX;
    for (int i = 0; i < trop; i++)
        cJSON_DeleteItemFromArray(liste, 0);
    return trop > 0 ? trop : 0;
}

static cJSON *metriques(void)
{
    cJSON *liste = cJSON_CreateArray();
    for (int i = 0; i < T.n; i++) {
        const Serie *s = &T.series[i];
        cJSON *m = NULL, *x;
        cJSON_ArrayForEach(x, liste) if (!strcmp(texte_de(x, "name"), s->nom)) m = x;
        bool durees = !strcmp(s->unite, "s");
        const char *genre = durees ? "histogram" : "sum";
        if (!m) {
            cJSON_AddItemToArray(liste, m = cJSON_CreateObject());
            poser_texte(m, "name", s->nom);
            poser_texte(m, "unit", s->unite);
            cJSON *d = cJSON_AddObjectToObject(m, genre);
            poser_nombre(d, "aggregationTemporality", 2);
            if (!durees)
                cJSON_AddTrueToObject(d, "isMonotonic");
            cJSON_AddArrayToObject(d, "dataPoints");
        }
        cJSON *p = cJSON_CreateObject();
        cJSON_AddItemToArray(cJSON_GetObjectItem(cJSON_GetObjectItem(m, genre), "dataPoints"), p);
        poser_date(p, "startTimeUnixNano", T.debut);
        poser_date(p, "timeUnixNano", lire_horloge(CLOCK_REALTIME));
        poser(p, "attributes", attributs(s->etiquettes));
        if (durees) {
            cJSON *cases = cJSON_AddArrayToObject(p, "bucketCounts");
            long long n = 0;
            for (int c = 0; c <= BORNES; c++) {
                char *texte = composer("%lld", s->cases[c]);
                cJSON_AddItemToArray(cases, cJSON_CreateString(texte));
                free(texte);
                n += s->cases[c];
            }
            poser_date(p, "count", n);
            poser_nombre(p, "sum", s->total);
            poser(p, "explicitBounds", cJSON_CreateDoubleArray(DUREES, BORNES));
        } else if (!strcmp(s->unite, "EUR"))
            poser_nombre(p, "asDouble", s->total);
        else
            poser_date(p, "asInt", (int64_t)s->total);
    }
    return liste;
}

static size_t ignorer(char *octets, size_t un, size_t n, void *ou)
{
    (void)octets, (void)ou;
    return un * n;
}

/// Le contenu est prêté : il est décroché de l'enveloppe avant de la détruire.
static bool remettre(const char *chemin, const char *ressource, const char *portee, const char *nom, cJSON *contenu)
{
    cJSON *corps = cJSON_CreateObject(), *r = cJSON_CreateObject(), *p = cJSON_CreateObject(), *service = cJSON_CreateObject();
    cJSON_AddItemToArray(cJSON_AddArrayToObject(corps, ressource), r);
    poser_texte(service, "service.name", SERVICE);
    poser_texte(service, "service.instance.id", INSTANCE);
    cJSON_AddItemToObject(cJSON_AddObjectToObject(r, "resource"), "attributes", attributs(service));
    cJSON_AddItemToArray(cJSON_AddArrayToObject(r, portee), p);
    poser_texte(cJSON_AddObjectToObject(p, "scope"), "name", "cursus.agent");
    cJSON_AddItemReferenceToObject(p, nom, contenu);
    char *url = composer("%s/v1/%s", COLLECTEUR, chemin);
    const char *echec = poster(url, corps, 2, NULL, NULL, ignorer, NULL);
    free(url);
    cJSON_Delete(service);
    cJSON_Delete(corps);
    return !echec;
}

static void envoyer(void)
{
    if (!*COLLECTEUR)
        return;
    if (cJSON_GetArraySize(T.spans)) {
        if (!remettre("traces", "resourceSpans", "scopeSpans", "spans", T.spans))
            return; // On garde ce qui reste, et on réessaie après la mission suivante.
        cJSON_Delete(T.spans);
        T.spans = cJSON_CreateArray();
    }
    cJSON *m = metriques();
    bool recu = remettre("metrics", "resourceMetrics", "scopeMetrics", "metrics", m);
    cJSON_Delete(m);
    if (recu && cJSON_GetArraySize(T.journaux) && remettre("logs", "resourceLogs", "scopeLogs", "logRecords", T.journaux)) {
        cJSON_Delete(T.journaux);
        T.journaux = cJSON_CreateArray();
    }
}

// ---- L'agent, et ses trois sortes de spans ----

typedef struct {
    const cJSON *regles;
    const char *tache, *conversation;
    char trace[33];
    Span *spans;
    int n, tours;
    double entree, sortie, cout;
} Mission;

/// Le span rendu est valable jusqu'au prochain appel : ajouter un span peut déplacer les précédents.
/// « parent » vient souvent de ce tableau : on le recopie avant de l'agrandir.
static Span *ouvrir(Mission *m, char *nom, int genre, const char *parent, cJSON *a)
{
    char copie[17];
    snprintf(copie, sizeof copie, "%s", parent);
    m->spans = reserver(m->spans, sizeof(Span) * (size_t)(m->n + 1));
    Span *s = &m->spans[m->n];
    *s = (Span){.nom = nom, .genre = genre, .a = a, .debut = lire_horloge(CLOCK_REALTIME), .chrono = lire_horloge(CLOCK_MONOTONIC)};
    snprintf(s->trace, sizeof s->trace, "%s", m->trace);
    snprintf(s->parent, sizeof s->parent, "%s", copie);
    hasard(s->id, 8);
    poser_texte(a, "gen_ai.agent.name", AGENT);
    if (m->conversation)
        poser_texte(a, "gen_ai.conversation.id", m->conversation);
    m->n++;
    return s;
}

static cJSON *commun(void)
{
    cJSON *o = cJSON_CreateObject();
    poser_texte(o, "gen_ai.operation.name", "chat");
    poser_texte(o, "gen_ai.provider.name", FOURNISSEUR);
    poser_texte(o, "gen_ai.request.model", MODELE);
    return o;
}

typedef struct {
    Span *span;
    Tampon reste, contenu;
    cJSON *appels, *usage;
    char fin[32];
    bool vu;
} Flux;

static void prolonger(cJSON *o, const char *nom, const char *suite)
{
    if (!suite)
        return;
    char *texte = composer("%s%s", texte_de(o, nom), suite);
    poser_texte(o, nom, texte);
    free(texte);
}

static void lire_morceau(Flux *f, const cJSON *x)
{
    if (!f->vu) {
        double premier = ecoule(f->span);
        poser_nombre(f->span->a, "gen_ai.response.time_to_first_chunk!", premier);
        mesurer("gen_ai.client.inference.time_to_first_chunk", premier, commun(), NULL);
        f->vu = true;
    }
    if (texte_de(x, "id"))
        poser_texte(f->span->a, "gen_ai.response.id", texte_de(x, "id"));
    if (texte_de(x, "model"))
        poser_texte(f->span->a, "gen_ai.response.model", texte_de(x, "model"));
    const cJSON *usage = cJSON_GetObjectItem(x, "usage"), *choix, *bout;
    if (cJSON_IsObject(usage)) {
        cJSON_Delete(f->usage);
        f->usage = cJSON_Duplicate(usage, true);
    }
    cJSON_ArrayForEach(choix, cJSON_GetObjectItem(x, "choices"))
    {
        if (texte_de(choix, "finish_reason"))
            snprintf(f->fin, sizeof f->fin, "%s", texte_de(choix, "finish_reason"));
        const cJSON *delta = cJSON_GetObjectItem(choix, "delta");
        const char *contenu = texte_de(delta, "content");
        if (contenu)
            ajouter(&f->contenu, contenu, strlen(contenu));
        cJSON_ArrayForEach(bout, cJSON_GetObjectItem(delta, "tool_calls"))
        {
            const cJSON *index = cJSON_GetObjectItem(bout, "index");
            int rang = cJSON_IsNumber(index) && index->valueint >= 0 && index->valueint < 64 ? index->valueint : 0; // Un modèle ne réserve pas notre mémoire.
            while (cJSON_GetArraySize(f->appels) <= rang)
                cJSON_AddItemToArray(f->appels, cJSON_Parse("{\"id\":\"\",\"type\":\"function\",\"function\":{\"name\":\"\",\"arguments\":\"\"}}"));
            cJSON *appel = cJSON_GetArrayItem(f->appels, rang), *fonction = cJSON_GetObjectItem(appel, "function");
            const cJSON *neuf = cJSON_GetObjectItem(bout, "function");
            prolonger(appel, "id", texte_de(bout, "id"));
            prolonger(fonction, "name", texte_de(neuf, "name"));
            prolonger(fonction, "arguments", texte_de(neuf, "arguments"));
        }
    }
}

static size_t suivre(char *octets, size_t un, size_t n, void *ou)
{
    Flux *f = ou;
    ajouter(&f->reste, octets, un * n);
    char *debut = f->reste.octets;
    for (char *bout; (bout = strchr(debut, '\n')); debut = bout + 1) {
        *bout = 0;
        if (strncmp(debut, "data:", 5) || strstr(debut, "[DONE]"))
            continue;
        cJSON *x = cJSON_Parse(debut + 5);
        if (!x)
            return 0; // curl s'arrête, et « poster » rend « reponse ».
        lire_morceau(f, x);
        cJSON_Delete(x);
    }
    f->reste.taille -= (size_t)(debut - f->reste.octets);
    memmove(f->reste.octets, debut, f->reste.taille + 1);
    return un * n;
}

static double nombre_de(const cJSON *o, const char *nom)
{
    const cJSON *v = cJSON_GetObjectItem(o, nom);
    return cJSON_IsNumber(v) ? v->valuedouble : 0;
}

static void adresse_du_modele(cJSON *a)
{
    CURLU *u = curl_url();
    char *hote = NULL, *port = NULL;
    curl_url_set(u, CURLUPART_URL, LLM, 0);
    if (!curl_url_get(u, CURLUPART_HOST, &hote, 0))
        poser_texte(a, "server.address", hote);
    if (!curl_url_get(u, CURLUPART_PORT, &port, CURLU_DEFAULT_PORT))
        poser_nombre(a, "server.port", atoi(port));
    curl_free(hote);
    curl_free(port);
    curl_url_cleanup(u);
}

/// Rend le message du modèle, ou NULL et la sorte d'échec.
static cJSON *discuter(Mission *m, cJSON *messages, cJSON *contrats, const char **echec)
{
    cJSON *a = commun();
    poser(a, "gen_ai.request.stream", cJSON_CreateTrue());
    adresse_du_modele(a);
    Span *s = ouvrir(m, composer("chat %s", MODELE), CLIENT, m->spans[0].id, a);
    m->tours++;
    Flux f = {.span = s, .appels = cJSON_CreateArray()};
    ajouter(&f.contenu, "", 0);
    cJSON *corps = cJSON_CreateObject(), *options = cJSON_CreateObject();
    poser_texte(corps, "model", MODELE);
    cJSON_AddItemReferenceToObject(corps, "messages", messages);
    cJSON_AddItemReferenceToObject(corps, "tools", contrats);
    poser_nombre(corps, "temperature", 0);
    poser_nombre(corps, "max_tokens", 700);
    poser(corps, "stream", cJSON_CreateTrue());
    poser(options, "include_usage", cJSON_CreateTrue());
    poser(corps, "stream_options", options);
    char *url = composer("%s/chat/completions", LLM), *contexte = entete(s);
    char *cle = getenv("LLM_API_KEY") ? composer("Authorization: Bearer %s", getenv("LLM_API_KEY")) : NULL;
    *echec = poster(url, corps, 120, contexte, cle, suivre, &f);
    if (!*echec && strcmp(f.fin, "stop") && strcmp(f.fin, "tool_calls"))
        *echec = "reponse";
    if (f.usage) { // Même en panne, les jetons déjà payés sont comptés.
        double entree = nombre_de(f.usage, "prompt_tokens"), sortie = nombre_de(f.usage, "completion_tokens");
        double cache = nombre_de(cJSON_GetObjectItem(f.usage, "prompt_tokens_details"), "cached_tokens");
        double cout = ((entree - cache) * PRIX[0] + cache * PRIX[1] + sortie * PRIX[2]) / 1e6;
        m->entree += entree, m->sortie += sortie, m->cout += cout;
        poser_nombre(s->a, "gen_ai.usage.input_tokens", entree);
        poser_nombre(s->a, "gen_ai.usage.output_tokens", sortie);
        poser_nombre(s->a, "cursus.cout!", cout);
        if (cache > 0)
            poser_nombre(s->a, "gen_ai.usage.cache_read.input_tokens", cache);
        serie("gen_ai.client.inference.usage.input_tokens", "{token}", commun())->total += entree;
        serie("gen_ai.client.inference.usage.cache_read.input_tokens", "{token}", commun())->total += cache;
        serie("gen_ai.client.inference.usage.output_tokens", "{token}", commun())->total += sortie;
        cJSON *e = cJSON_CreateObject();
        poser_texte(e, "gen_ai.agent.name", AGENT);
        poser_texte(e, "gen_ai.request.model", MODELE);
        serie("cursus.cout", "EUR", e)->total += cout;
    }
    if (*f.fin) {
        const char *fin = f.fin;
        poser(s->a, "gen_ai.response.finish_reasons", cJSON_CreateStringArray(&fin, 1));
    }
    mesurer("gen_ai.client.inference.duration", finir(s, *echec), commun(), *echec);
    cJSON *message = NULL;
    if (!*echec) {
        message = cJSON_CreateObject();
        poser_texte(message, "role", "assistant");
        poser_texte(message, "content", f.contenu.octets);
        if (cJSON_GetArraySize(f.appels))
            poser(message, "tool_calls", cJSON_Duplicate(f.appels, true));
    }
    free(url), free(contexte), free(cle), free(f.reste.octets), free(f.contenu.octets);
    cJSON_Delete(corps), cJSON_Delete(f.appels), cJSON_Delete(f.usage);
    return message;
}

static cJSON *erreur_locale(const char *texte)
{
    cJSON *o = cJSON_CreateObject();
    poser_texte(o, "erreur", texte);
    return o;
}

/// Rend le texte à donner au modèle, ou NULL si l'outil est injoignable. « erreur » reçoit la sorte d'échec.
static char *agir(Mission *m, const cJSON *appel, const cJSON *contrats, const char **erreur)
{
    const cJSON *fonction = cJSON_GetObjectItem(appel, "function"), *c;
    const char *nom = "inconnu"; // Un nom inventé par le modèle ne crée pas une nouvelle série.
    cJSON_ArrayForEach(c, contrats)
    {
        const char *connu = texte_de(cJSON_GetObjectItem(c, "function"), "name");
        if (connu && !strcmp(connu, texte_de(fonction, "name")))
            nom = connu;
    }
    cJSON *a = cJSON_CreateObject(), *resultat = NULL, *arguments = cJSON_Parse(texte_de(fonction, "arguments"));
    poser_texte(a, "gen_ai.operation.name", "execute_tool");
    poser_texte(a, "gen_ai.tool.name", nom);
    poser_texte(a, "gen_ai.tool.type", "function");
    poser_texte(a, "gen_ai.tool.call.id", texte_de(appel, "id"));
    Span *s = ouvrir(m, composer("execute_tool %s", nom), INTERNE, m->spans[0].id, a);
    *erreur = NULL;
    if (!arguments) {
        *erreur = "arguments";
        resultat = erreur_locale("les arguments ne sont pas du JSON");
    } else if (!strcmp(nom, "inconnu")) {
        *erreur = "outil";
        resultat = erreur_locale("outil inconnu");
    } else {
        Tampon recu = {0};
        char *url = composer("%s/outils/%s", OUTILS, nom), *contexte = entete(s);
        *erreur = poster(url, arguments, 120, contexte, NULL, recevoir, &recu);
        if (!*erreur) {
            resultat = cJSON_Parse(recu.octets);
            *erreur = !resultat ? "reponse" : cJSON_HasObjectItem(resultat, "erreur") ? "outil" : NULL;
        }
        free(url), free(contexte), free(recu.octets);
    }
    char *texte = resultat ? cJSON_PrintUnformatted(resultat) : NULL;
    if (CONTENU && arguments) {
        nettoyer(arguments);
        poser(s->a, "gen_ai.tool.call.arguments", cJSON_Duplicate(arguments, true));
    }
    if (CONTENU && resultat) {
        nettoyer(resultat);
        poser(s->a, "gen_ai.tool.call.result", cJSON_Duplicate(resultat, true));
    }
    cJSON *etiquettes = cJSON_CreateObject();
    poser_texte(etiquettes, "gen_ai.tool.name", nom);
    mesurer("gen_ai.execute_tool.duration", finir(s, *erreur), etiquettes, *erreur);
    cJSON_Delete(arguments), cJSON_Delete(resultat);
    return texte;
}

static cJSON *message_de(const char *role, const char *contenu)
{
    cJSON *o = cJSON_CreateObject();
    poser_texte(o, "role", role);
    poser_texte(o, "content", contenu);
    return o;
}

typedef struct {
    const char *etat;
    char *reponse, issue[32];
} Fin;

static void conclure(Fin *f, const char *etat, const char *reponse)
{
    snprintf(f->issue, sizeof f->issue, "%s", etat);
    f->etat = f->issue;
    f->reponse = composer("%s", reponse);
}

/// Traite les appels d'un message. Rend vrai quand la mission est finie.
static bool executer(Mission *m, const cJSON *appels, cJSON *messages, const cJSON *contrats, int *erreurs, Fin *f)
{
    const cJSON *appel;
    cJSON_ArrayForEach(appel, appels)
    {
        const cJSON *fonction = cJSON_GetObjectItem(appel, "function");
        if (!strcmp(texte_de(fonction, "name"), "terminer")) {
            cJSON *fin = cJSON_Parse(texte_de(fonction, "arguments"));
            const char *issue = texte_de(fin, "issue"), *texte = texte_de(fin, "compte_rendu");
            conclure(f, issue && texte ? issue : "erreur", issue && texte ? texte : "reponse");
            cJSON_Delete(fin);
            return true;
        }
        const char *erreur;
        char *contenu = agir(m, appel, contrats, &erreur);
        if (!contenu) {
            conclure(f, "erreur", erreur);
            return true;
        }
        *erreurs = erreur ? *erreurs + 1 : 0;
        cJSON *message = message_de("tool", contenu);
        poser_texte(message, "tool_call_id", texte_de(appel, "id"));
        cJSON_AddItemToArray(messages, message);
        cJSON_free(contenu);
        if (*erreurs == 3) {
            conclure(f, "echec", "3 erreurs d'outil de suite");
            return true;
        }
    }
    return false;
}

static void conduire(Mission *m, Fin *f)
{
    Tampon recu = {0};
    char *url = composer("%s/outils", OUTILS), *contexte = entete(&m->spans[0]);
    const char *echec = poster(url, NULL, 120, contexte, NULL, recevoir, &recu);
    cJSON *contrats = echec ? NULL : cJSON_Parse(recu.octets), *c;
    free(url), free(contexte), free(recu.octets);
    if (!cJSON_IsArray(contrats)) {
        cJSON_Delete(contrats);
        return conclure(f, "erreur", echec ? echec : "reponse");
    }
    cJSON_ArrayForEach(c, contrats) cJSON_DeleteItemFromObject(c, "effet");
    cJSON_AddItemToArray(contrats, cJSON_Duplicate(cJSON_GetObjectItem(m->regles, "terminer"), true));
    cJSON *messages = cJSON_CreateArray();
    cJSON_AddItemToArray(messages, message_de("system", texte_de(m->regles, "consigne")));
    cJSON_AddItemToArray(messages, message_de("user", m->tache));
    int erreurs = 0, muets = 0;
    while (!f->etat && m->tours < TOURS) {
        cJSON *message = discuter(m, messages, contrats, &echec);
        if (!message) {
            conclure(f, "erreur", echec);
            break;
        }
        cJSON_AddItemToArray(messages, message);
        const cJSON *appels = cJSON_GetObjectItem(message, "tool_calls");
        if (appels)
            executer(m, appels, messages, contrats, &erreurs, f);
        else if (++muets == 3)
            conclure(f, "echec", "le modèle ne termine pas la mission");
        else
            cJSON_AddItemToArray(messages, message_de("user", "Continue avec un outil, ou appelle « terminer »."));
    }
    if (!f->etat) {
        char *texte = composer("%d tours", m->tours);
        conclure(f, "budget", texte);
        free(texte);
    }
    cJSON_Delete(messages);
    cJSON_Delete(contrats);
}

static cJSON *contenu_masque(const char *role, const char *texte)
{
    char *propre = masquer(texte);
    cJSON *liste = cJSON_CreateArray(), *message = cJSON_CreateObject(), *partie = cJSON_CreateObject();
    poser_texte(partie, "type", "text");
    poser_texte(partie, "content", propre);
    poser_texte(message, "role", role);
    cJSON_AddItemToArray(cJSON_AddArrayToObject(message, "parts"), partie);
    if (!strcmp(role, "assistant"))
        poser_texte(message, "finish_reason", "stop");
    cJSON_AddItemToArray(liste, message);
    free(propre);
    return liste;
}

static void poser_suite(cJSON *o, const Mission *m, const Fin *f)
{
    poser_texte(o, "cursus.issue", f->etat);
    poser_nombre(o, "cursus.tours", m->tours);
    poser_nombre(o, "cursus.cout!", m->cout);
}

static void clore(Mission *m, const Fin *f)
{
    bool rate = !strcmp(f->etat, "echec") || !strcmp(f->etat, "budget") || !strcmp(f->etat, "erreur");
    Span *racine = &m->spans[0];
    double duree = finir(racine, rate ? f->etat : NULL);
    poser_suite(racine->a, m, f);
    poser_nombre(racine->a, "gen_ai.usage.input_tokens", m->entree);
    poser_nombre(racine->a, "gen_ai.usage.output_tokens", m->sortie);
    if (CONTENU) {
        poser(racine->a, "gen_ai.input.messages", contenu_masque("user", m->tache));
        poser(racine->a, "gen_ai.output.messages", contenu_masque("assistant", f->reponse));
    }
    cJSON *etiquettes = cJSON_CreateObject();
    poser_texte(etiquettes, "gen_ai.operation.name", "invoke_agent");
    poser_texte(etiquettes, "gen_ai.agent.name", AGENT);
    mesurer("gen_ai.invoke_agent.duration", duree, etiquettes, rate ? f->etat : NULL);
    // Le tri se fait à la fin, quand on sait : les échecs et les lenteurs restent toujours, le reste au tirage.
    bool gardee = rate || duree >= LENT_S || (double)strtoul(m->trace + 24, NULL, 16) / 4294967296.0 < ECHANTILLON;
    for (int i = 0; i < m->n && gardee; i++)
        cJSON_AddItemToArray(T.spans, otlp(&m->spans[i]));
    cJSON *j = cJSON_CreateObject(), *suite = cJSON_CreateObject();
    poser_date(j, "timeUnixNano", racine->fin);
    poser_nombre(j, "severityNumber", rate ? 13 : 9);
    poser_texte(j, "severityText", rate ? "WARN" : "INFO");
    poser_texte(j, "traceId", m->trace);
    poser_texte(j, "spanId", racine->id);
    poser_texte(cJSON_AddObjectToObject(j, "body"), "stringValue", "mission terminée");
    poser_suite(suite, m, f);
    poser(suite, "cursus.trace_gardee", cJSON_CreateBool(gardee));
    poser(j, "attributes", attributs(suite));
    cJSON_Delete(suite);
    cJSON_AddItemToArray(T.journaux, j);
    borner(T.journaux);
    T.perdus += borner(T.spans);
}

static bool hexa(const char *s, int n)
{
    bool utile = false;
    for (int i = 0; i < n; i++) {
        if (!strchr("0123456789abcdef", s[i]))
            return false;
        utile |= s[i] != '0';
    }
    return utile;
}

static void traiter(const cJSON *demande, const cJSON *regles)
{
    Mission m = {.regles = regles, .tache = texte_de(demande, "tache"), .conversation = texte_de(demande, "conversation")};
    if (!m.tache)
        arreter("mission sans « tache »");
    char parent[17] = "";
    const char *c = texte_de(demande, "traceparent");
    if (c && strlen(c) == 55 && !strncmp(c, "00-", 3) && c[35] == '-' && c[52] == '-' && hexa(c + 3, 32) && hexa(c + 36, 16)) {
        snprintf(m.trace, sizeof m.trace, "%s", c + 3);
        snprintf(parent, sizeof parent, "%s", c + 36);
    } else
        hasard(m.trace, 16);
    cJSON *a = cJSON_CreateObject();
    poser_texte(a, "gen_ai.operation.name", "invoke_agent");
    poser_texte(a, "gen_ai.request.model", MODELE);
    ouvrir(&m, composer("invoke_agent %s", AGENT), INTERNE, parent, a);
    Fin f = {0};
    conduire(&m, &f);
    clore(&m, &f);
    cJSON *bilan = cJSON_CreateObject();
    poser_texte(bilan, "etat", f.etat);
    poser_texte(bilan, "reponse", f.reponse);
    poser_nombre(bilan, "tours", m.tours);
    poser_nombre(bilan, "jetons", m.entree + m.sortie);
    poser_nombre(bilan, "cout", round(m.cout * 1e6) / 1e6);
    poser_texte(bilan, "trace", m.trace);
    char *ligne = cJSON_PrintUnformatted(bilan);
    puts(ligne);
    fflush(stdout);
    cJSON_free(ligne);
    cJSON_Delete(bilan);
    free(f.reponse);
    for (int i = 0; i < m.n; i++) {
        free(m.spans[i].nom);
        cJSON_Delete(m.spans[i].a);
    }
    free(m.spans);
}

static cJSON *lire_json(const char *chemin)
{
    FILE *f = fopen(chemin, "r");
    if (!f)
        arreter("consignes illisibles");
    Tampon t = {0};
    char bloc[4096];
    for (size_t n; (n = fread(bloc, 1, sizeof bloc, f));)
        ajouter(&t, bloc, n);
    fclose(f);
    cJSON *o = cJSON_Parse(t.octets);
    free(t.octets);
    if (!o)
        arreter("consignes : JSON invalide");
    return o;
}

int main(int argc, char **argv)
{
    if (argc < 2)
        arreter("usage : agent consignes.json");
    LLM = lire("LLM_BASE_URL", ""), MODELE = lire("LLM_MODEL", "faux-llm-1"), OUTILS = lire("OUTILS_URL", ""), FOURNISSEUR = lire("LLM_PROVIDER", "local");
    COLLECTEUR = lire("OTEL_EXPORTER_OTLP_ENDPOINT", ""), SERVICE = lire("OTEL_SERVICE_NAME", "agent");
    CONTENU = !strcmp(lire("OTEL_INSTRUMENTATION_GENAI_CAPTURE_CONTENT", ""), "SPAN_ONLY"); // Toute autre valeur : aucun contenu.
    sscanf(lire("PRIX", "0,0,0"), "%lf,%lf,%lf", &PRIX[0], &PRIX[1], &PRIX[2]); // Entrée, cache, sortie, par million de jetons.
    ECHANTILLON = atof(lire("ECHANTILLON", "1")), LENT_S = atof(lire("LENT_S", "30")), TOURS = atoi(lire("TOURS", "12")), FILE_MAX = atoi(lire("FILE_MAX", "512"));
    for (int n = 0; n < BORNES; n++)
        DUREES[n] = 0.01 * (double)(1 << n);
    regcomp(&COURRIEL, "[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(\\.[A-Za-z0-9-]+)+", REG_EXTENDED);
    regcomp(&TELEPHONE, "(\\+33 ?|0)[1-9]([ .-]?[0-9]{2}){4}", REG_EXTENDED);
    hasard(INSTANCE, 8);
    curl_global_init(CURL_GLOBAL_DEFAULT);
    T.debut = lire_horloge(CLOCK_REALTIME), T.spans = cJSON_CreateArray(), T.journaux = cJSON_CreateArray();
    cJSON *regles = lire_json(argv[1]);
    char *ligne = NULL;
    size_t place = 0;
    while (getline(&ligne, &place, stdin) > 0) {
        cJSON *demande = cJSON_Parse(ligne);
        traiter(demande, regles);
        cJSON_Delete(demande);
        envoyer(); // Après la réponse : la personne n'attend pas nos mesures.
    }
    if (T.perdus)
        fprintf(stderr, "{\"spans_perdus\": %d}\n", T.perdus);
    free(ligne);
    for (int i = 0; i < T.n; i++) {
        cJSON_free(T.series[i].cle);
        cJSON_Delete(T.series[i].etiquettes);
    }
    cJSON_Delete(T.spans), cJSON_Delete(T.journaux), cJSON_Delete(regles);
    regfree(&COURRIEL), regfree(&TELEPHONE);
    curl_global_cleanup();
}
