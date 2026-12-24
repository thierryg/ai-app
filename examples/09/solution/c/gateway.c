/* Une petite gateway LLM : clés par équipe, quota, budget, repli, coûts. Usage : PORT=8100 ./gateway config.json */
#define _GNU_SOURCE
#include "http.h"

#include <cjson/cJSON.h>
#include <curl/curl.h>
#include <locale.h>
#include <math.h>
#include <openssl/evp.h>
#include <pthread.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <wchar.h>
#include <wctype.h>

enum { TAILLE_MAX = 1024 * 1024, CIBLES_MAX = 64, EQUIPES_MAX = 64 };

/* L'état d'une cible. Deux alias peuvent partager la même. */
struct etat {
    const char *nom;
    int echecs;
    double repos_jusqu_a;
};

/* 1 $ par million de jetons = 1 000 nanodollars par jeton. Des entiers : aucune erreur d'arrondi cumulée. */
struct cible {
    const char *nom, *url, *modele, *cle_env;
    long long entree, cache, sortie;
    long delai_ms;
    struct etat *etat;
};

struct compte {
    const char *nom, *cle_sha256;
    const cJSON *modeles;
    long long budget, depense, reserve, requetes, jetons[3];
    int par_minute, premiere, presentes, jour;
    double *arrivees; /* Une file circulaire : la plus ancienne est à l'indice « premiere ». */
};

static const cJSON *config;
static struct etat etats[CIBLES_MAX];
static struct compte comptes[EQUIPES_MAX];
static int nombre_comptes;
static pthread_mutex_t verrou = PTHREAD_MUTEX_INITIALIZER; /* Protège les comptes, l'état des cibles et le journal. */

static double maintenant(void)
{
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return (double)t.tv_sec + (double)t.tv_nsec / 1e9;
}

static const cJSON *champ(const cJSON *objet, const char *nom)
{
    return cJSON_GetObjectItemCaseSensitive(objet, nom);
}

static const char *chaine(const cJSON *objet, const char *nom)
{
    return cJSON_GetStringValue(champ(objet, nom));
}

static bool entier(const cJSON *n, long long *valeur)
{
    if (!cJSON_IsNumber(n) || n->valuedouble != floor(n->valuedouble) || fabs(n->valuedouble) > 9e15)
        return false;
    *valeur = (long long)n->valuedouble;
    return true;
}

static double reglage(const cJSON *objet, const char *nom)
{
    const cJSON *n = champ(objet, nom);
    if (!cJSON_IsNumber(n)) {
        fprintf(stderr, "configuration : nombre attendu dans « %s »\n", nom);
        exit(1);
    }
    return n->valuedouble;
}

/* ---- Refuser ---- */

struct refus {
    int code, attente; /* Secondes, ou 0 s'il est inutile d'attendre. */
    const char *genre, *message;
};

/* Remplit le refus et rend faux, pour s'écrire en une ligne chez l'appelant. */
static bool refuser(struct refus *r, int code, const char *genre, const char *message, int attente)
{
    *r = (struct refus){code, attente, genre, message};
    return false;
}

/* ---- Coûts et comptes ---- */

struct facture {
    long long entree, cache, sortie, cout;
};

/* Rend faux si les compteurs sont inutilisables : la facture ne change pas. */
static bool facturer(const struct cible *c, const cJSON *usage, struct facture *f)
{
    long long entree, sortie, cache = 0;
    const cJSON *en_cache = champ(champ(usage, "prompt_tokens_details"), "cached_tokens");
    if (!entier(champ(usage, "prompt_tokens"), &entree) || !entier(champ(usage, "completion_tokens"), &sortie) || entree < 0 || sortie < 0)
        return false;
    if (cJSON_IsNumber(en_cache) && (!entier(en_cache, &cache) || cache < 0))
        return false;
    cache = cache < entree ? cache : entree;
    *f = (struct facture){entree, cache, sortie, (entree - cache) * c->entree + cache * c->cache + sortie * c->sortie};
    return true;
}

/* Les trois fonctions suivantes s'appellent verrou pris. */
static void nouveau_jour(struct compte *c)
{
    time_t t = time(NULL);
    struct tm date;
    gmtime_r(&t, &date);
    if (date.tm_yday == c->jour)
        return;
    c->jour = date.tm_yday; /* Les réservations en cours survivent à minuit. */
    c->depense = c->requetes = 0;
    memset(c->jetons, 0, sizeof c->jetons);
}

static bool quota(struct compte *c, struct refus *r)
{
    double t = maintenant();
    while (c->presentes && t - c->arrivees[c->premiere] >= 60) {
        c->premiere = (c->premiere + 1) % c->par_minute;
        c->presentes--;
    }
    if (c->presentes >= c->par_minute)
        return refuser(r, 429, "quota", "trop de requêtes pour cette équipe", c->par_minute ? 60 - (int)(t - c->arrivees[c->premiere]) : 60);
    c->arrivees[(c->premiere + c->presentes++) % c->par_minute] = t;
    return true;
}

static bool reserver(struct compte *c, long long montant, struct refus *r)
{
    nouveau_jour(c);
    if (c->depense + c->reserve + montant > c->budget)
        return refuser(r, 402, "budget", "budget du jour insuffisant pour cette requête", 0);
    c->reserve += montant;
    return true;
}

static struct compte *identifier(const struct requete *r)
{
    char *valeur = entete(r, "Authorization"), hexa[65];
    const char *cle = valeur ? valeur : "";
    unsigned char resume[EVP_MAX_MD_SIZE];
    if (!strncmp(cle, "Bearer ", 7))
        cle += 7;
    EVP_Digest(cle, strlen(cle), resume, NULL, EVP_sha256(), NULL); /* Le fichier de configuration ne contient que des empreintes. */
    free(valeur);
    for (int i = 0; i < 32; i++)
        sprintf(hexa + 2 * i, "%02x", resume[i]);
    for (int i = 0; i < nombre_comptes; i++)
        if (!strcmp(comptes[i].cle_sha256, hexa))
            return &comptes[i];
    return NULL;
}

/* ---- Préparer la demande ---- */

/* L'alias « auto » devient un alias réel, par une règle lisible. */
static const char *choisir(const char *demande, const cJSON *corps)
{
    const cJSON *regle = champ(champ(config, "routage"), demande), *mot;
    if (!regle)
        return demande;
    const cJSON *messages = champ(corps, "messages"), *contenu = champ(cJSON_GetArrayItem(messages, cJSON_GetArraySize(messages) - 1), "content");
    char *texte = cJSON_IsString(contenu) ? strdup(contenu->valuestring) : contenu ? cJSON_PrintUnformatted(contenu) : strdup("");
    size_t taille = strlen(texte) + 1;
    wchar_t *lettres = malloc(taille * sizeof *lettres), cherche[128]; /* Des lettres, pas des octets : « é » en occupe deux. */
    size_t n = lettres ? mbstowcs(lettres, texte, taille) : (size_t)-1;
    bool difficile = n == (size_t)-1 || (double)n > reglage(regle, "longueur");
    for (size_t i = 0; !difficile && i < n; i++)
        lettres[i] = (wchar_t)towlower((wint_t)lettres[i]);
    cJSON_ArrayForEach(mot, champ(regle, "mots"))
        difficile = difficile || (cJSON_IsString(mot) && mbstowcs(cherche, mot->valuestring, 128) < 128 && wcsstr(lettres, cherche));
    free(lettres);
    free(texte);
    return chaine(regle, difficile ? "difficile" : "simple");
}

/* Contrôle et borne la demande. Rend la liste des cibles possibles, ou NULL avec le refus rempli. */
static const cJSON *preparer(const struct compte *c, cJSON *corps, long long *sortie, struct refus *r)
{
    const cJSON *messages = champ(corps, "messages"), *n = champ(corps, "n"), *autorise;
    if (!cJSON_IsObject(corps) || !cJSON_IsArray(messages) || !cJSON_IsObject(cJSON_GetArrayItem(messages, cJSON_GetArraySize(messages) - 1))) {
        refuser(r, 400, "requete", "JSON avec « model » et « messages » attendu", 0);
        return NULL;
    }
    const char *demande = chaine(corps, "model");
    bool permis = false;
    cJSON_ArrayForEach(autorise, c->modeles) permis = permis || (demande && cJSON_IsString(autorise) && !strcmp(autorise->valuestring, demande));
    if (!permis) {
        refuser(r, 403, "modele", "modèle non autorisé pour cette équipe", 0);
        return NULL;
    }
    if (n && !(cJSON_IsNumber(n) && n->valuedouble == 1)) { /* n = 50 multiplierait la sortie, donc la dépense, par 50. */
        refuser(r, 400, "requete", "« n » doit valoir 1", 0);
        return NULL;
    }
    const cJSON *voulu = champ(corps, "max_completion_tokens");
    if (!voulu || cJSON_IsNull(voulu))
        voulu = champ(corps, "max_tokens");
    long long maximum = (long long)reglage(config, "sortie_max");
    *sortie = maximum;
    if (voulu && !cJSON_IsNull(voulu) && (!entier(voulu, sortie) || *sortie < 1)) {
        refuser(r, 400, "requete", "« max_tokens » doit être un entier positif", 0);
        return NULL;
    }
    *sortie = *sortie < maximum ? *sortie : maximum;
    cJSON_DeleteItemFromObjectCaseSensitive(corps, "max_completion_tokens");
    cJSON_DeleteItemFromObjectCaseSensitive(corps, "max_tokens");
    cJSON_AddNumberToObject(corps, "max_tokens", (double)*sortie);
    if (cJSON_IsTrue(champ(corps, "stream"))) { /* Sans ce compteur, un flux n'a pas de prix. */
        cJSON_DeleteItemFromObjectCaseSensitive(corps, "stream_options");
        cJSON_AddTrueToObject(cJSON_AddObjectToObject(corps, "stream_options"), "include_usage");
    }
    const char *alias = choisir(chaine(corps, "model"), corps);
    const cJSON *cibles = alias ? champ(champ(config, "modeles"), alias) : NULL;
    if (!cibles)
        refuser(r, 403, "modele", "alias sans cible dans la configuration", 0);
    return cibles;
}

static struct cible lire_cible(const cJSON *c)
{
    struct cible x = {chaine(c, "nom"), chaine(c, "url"), chaine(c, "modele"), chaine(c, "cle_env"), llround(reglage(c, "entree") * 1000),
                      llround(reglage(c, "cache") * 1000), llround(reglage(c, "sortie") * 1000), (long)reglage(c, "delai_ms"), NULL};
    for (int i = 0; i < CIBLES_MAX && !x.etat; i++)
        if (etats[i].nom && !strcmp(etats[i].nom, x.nom))
            x.etat = &etats[i];
    return x;
}

/* ---- Appeler un fournisseur ---- */

struct appel {
    const struct requete *client;
    const struct cible *cible;
    CURL *curl;
    bool flux, commence; /* « commence » : des mots sont déjà partis, plus aucun repli n'est possible. */
    int tentatives;
    char *recu; /* Le corps entier, ou la ligne en cours d'un flux. */
    size_t longueur;
    struct facture facture;
};

static bool garder(struct appel *a, const char *octets, size_t n)
{
    char *plus = realloc(a->recu, a->longueur + n + 1);
    if (!plus)
        return false;
    a->recu = plus;
    memcpy(a->recu + a->longueur, octets, n);
    a->longueur += n;
    a->recu[a->longueur] = '\0';
    return true;
}

/* Retient le compteur au passage. Un paquet peut couper une ligne en deux : on la recolle. */
static bool lire_lignes(struct appel *a, const char *octets, size_t n)
{
    while (n) {
        const char *fin = memchr(octets, '\n', n);
        size_t bout = fin ? (size_t)(fin - octets) + 1 : n;
        if (!garder(a, octets, bout))
            return false;
        if (fin) {
            if (!strncmp(a->recu, "data: {", 7) && strstr(a->recu, "\"usage\"")) {
                cJSON *bloc = cJSON_Parse(a->recu + 6);
                facturer(a->cible, champ(bloc, "usage"), &a->facture);
                cJSON_Delete(bloc);
            }
            a->longueur = 0;
        }
        octets += bout;
        n -= bout;
    }
    return true;
}

static size_t recevoir(char *octets, size_t unite, size_t nombre, void *contexte)
{
    struct appel *a = contexte;
    size_t n = unite * nombre;
    long code = 0;
    curl_easy_getinfo(a->curl, CURLINFO_RESPONSE_CODE, &code);
    if (!a->flux || code != 200)
        return a->longueur + n <= 16 * TAILLE_MAX && garder(a, octets, n) ? n : 0;
    if (!a->commence) { /* Le premier octet du fournisseur engage la réponse au client. */
        char entetes[256];
        snprintf(entetes, sizeof entetes, "X-Fournisseur: %.64s\r\nX-Tentatives: %d\r\n", a->cible->nom, a->tentatives);
        a->commence = true;
        if (!commencer_flux(a->client, entetes))
            return 0;
    }
    return lire_lignes(a, octets, n) && envoyer(a->client->prise, octets, n) ? n : 0; /* Client parti : 0 coupe aussi l'appel au modèle. */
}

/* Rend le code HTTP, ou 0 si le fournisseur n'a pas répondu correctement. */
static long appeler(struct appel *a, cJSON *corps)
{
    char url[1024], autorisation[1024];
    const struct cible *c = a->cible;
    cJSON_ReplaceItemInObjectCaseSensitive(corps, "model", cJSON_CreateString(c->modele));
    char *envoi = cJSON_PrintUnformatted(corps);
    snprintf(url, sizeof url, "%s/chat/completions", c->url);
    struct curl_slist *entetes = curl_slist_append(NULL, "Content-Type: application/json");
    if (c->cle_env) {
        const char *cle = getenv(c->cle_env);
        snprintf(autorisation, sizeof autorisation, "Authorization: Bearer %s", cle ? cle : "");
        entetes = curl_slist_append(entetes, autorisation);
    }
    a->curl = curl_easy_init();
    curl_easy_setopt(a->curl, CURLOPT_URL, url);
    curl_easy_setopt(a->curl, CURLOPT_HTTPHEADER, entetes);
    curl_easy_setopt(a->curl, CURLOPT_POSTFIELDS, envoi);
    curl_easy_setopt(a->curl, CURLOPT_NOSIGNAL, 1L);
    curl_easy_setopt(a->curl, CURLOPT_WRITEFUNCTION, recevoir);
    curl_easy_setopt(a->curl, CURLOPT_WRITEDATA, a);
    curl_easy_setopt(a->curl, CURLOPT_CONNECTTIMEOUT_MS, c->delai_ms);
    if (a->flux) { /* Un flux peut durer longtemps : seul le silence est limité, à la seconde près. */
        curl_easy_setopt(a->curl, CURLOPT_LOW_SPEED_LIMIT, 1L);
        curl_easy_setopt(a->curl, CURLOPT_LOW_SPEED_TIME, (c->delai_ms + 999) / 1000);
    } else {
        curl_easy_setopt(a->curl, CURLOPT_TIMEOUT_MS, c->delai_ms);
    }
    a->longueur = 0;
    long code = 0;
    if (curl_easy_perform(a->curl) == CURLE_OK)
        curl_easy_getinfo(a->curl, CURLINFO_RESPONSE_CODE, &code);
    curl_easy_cleanup(a->curl);
    curl_slist_free_all(entetes);
    free(envoi);
    return code;
}

static void noter(struct etat *e, bool reussi)
{
    pthread_mutex_lock(&verrou);
    e->echecs = reussi ? 0 : e->echecs + 1;
    if (e->echecs >= (int)reglage(config, "echecs_max"))
        e->repos_jusqu_a = maintenant() + reglage(config, "repos_ms") / 1000;
    pthread_mutex_unlock(&verrou);
}

/* Parcourt les cibles dans l'ordre. Rend le code à transmettre, ou 0 si aucune ne répond. */
static long essayer(struct appel *a, struct cible *cibles, int n, cJSON *corps)
{
    for (int i = 0; i < n; i++) {
        pthread_mutex_lock(&verrou);
        bool repos = cibles[i].etat->repos_jusqu_a > maintenant();
        pthread_mutex_unlock(&verrou);
        if (repos) /* Inutile d'attendre son délai. */
            continue;
        a->cible = &cibles[i];
        a->tentatives++;
        long code = appeler(a, corps);
        bool bon = a->commence, fautive = code == 400 || code == 404 || code == 413 || code == 422;
        if (!a->flux && code == 200) {
            cJSON *lu = cJSON_Parse(a->recu); /* Un 200 illisible est une panne comme une autre. */
            bon = lu != NULL;
            facturer(a->cible, champ(lu, "usage"), &a->facture);
            cJSON_Delete(lu);
        }
        noter(cibles[i].etat, bon || fautive); /* Un 401 est un échec : c'est notre clé, pas celle du client. */
        if (bon || fautive)
            return bon ? 200 : code; /* La requête est fautive : elle le serait ailleurs aussi. */
    }
    a->cible = NULL;
    return 0;
}

/* ---- Répondre ---- */

struct trace {
    struct compte *compte;
    const char *cible;
    int statut, tentatives;
    long long reserve;
    struct facture facture;
    double debut;
};

/* Rend la réservation, inscrit la dépense, écrit le journal. Ni la clé, ni le texte : seulement de quoi expliquer la facture. */
static void solder(const struct trace *t)
{
    cJSON *j = cJSON_CreateObject();
    cJSON_AddItemToObject(j, "equipe", t->compte ? cJSON_CreateString(t->compte->nom) : cJSON_CreateNull());
    cJSON_AddItemToObject(j, "cible", t->cible ? cJSON_CreateString(t->cible) : cJSON_CreateNull());
    cJSON_AddNumberToObject(j, "statut", t->statut);
    cJSON_AddNumberToObject(j, "tentatives", t->tentatives);
    cJSON_AddNumberToObject(j, "entree", (double)t->facture.entree);
    cJSON_AddNumberToObject(j, "cache", (double)t->facture.cache);
    cJSON_AddNumberToObject(j, "sortie", (double)t->facture.sortie);
    cJSON_AddNumberToObject(j, "cout", (double)t->facture.cout);
    cJSON_AddNumberToObject(j, "ms", round((maintenant() - t->debut) * 1000));
    char *ligne = cJSON_PrintUnformatted(j);
    pthread_mutex_lock(&verrou);
    if (t->compte) {
        t->compte->reserve -= t->reserve;
        t->compte->depense += t->facture.cout;
        t->compte->requetes += t->statut == 200;
        t->compte->jetons[0] += t->facture.entree;
        t->compte->jetons[1] += t->facture.cache;
        t->compte->jetons[2] += t->facture.sortie;
    }
    puts(ligne);
    fflush(stdout);
    pthread_mutex_unlock(&verrou);
    free(ligne);
    cJSON_Delete(j);
}

static void repondre_refus(const struct requete *r, const struct refus *x)
{
    char attente[48] = "";
    if (x->attente)
        snprintf(attente, sizeof attente, "Retry-After: %d\r\n", x->attente);
    cJSON *j = cJSON_CreateObject(), *e = cJSON_AddObjectToObject(j, "error");
    cJSON_AddStringToObject(e, "type", x->genre);
    cJSON_AddStringToObject(e, "message", x->message);
    char *texte = cJSON_PrintUnformatted(j);
    repondre(r, x->code, "application/json", attente, texte, strlen(texte));
    free(texte);
    cJSON_Delete(j);
}

static void couts(const struct requete *r)
{
    struct refus x;
    struct compte *c = identifier(r);
    if (!c || strcmp(r->chemin, "/couts")) {
        c ? refuser(&x, 404, "chemin", "chemin inconnu", 0) : refuser(&x, 401, "cle", "clé absente ou inconnue", 0);
        repondre_refus(r, &x);
        return;
    }
    char bilan[512];
    pthread_mutex_lock(&verrou);
    nouveau_jour(c);
    int n = snprintf(bilan, sizeof bilan, "{\"equipe\": \"%.64s\", \"budget\": %lld, \"depense\": %lld, \"reserve\": %lld, \"requetes\": %lld, \"entree\": %lld, \"cache\": %lld, \"sortie\": %lld}",
                     c->nom, c->budget, c->depense, c->reserve, c->requetes, c->jetons[0], c->jetons[1], c->jetons[2]);
    pthread_mutex_unlock(&verrou);
    repondre(r, 200, "application/json", "", bilan, (size_t)n);
}

/* Rend vrai si la demande est admise : elle est alors prête, et son pire prix est réservé. */
static bool admettre(const struct requete *r, struct trace *t, cJSON **corps, struct cible *cibles, int *n, struct refus *x)
{
    if (!(t->compte = identifier(r)))
        return refuser(x, 401, "cle", "clé absente ou inconnue", 0);
    if (strcmp(r->chemin, "/v1/chat/completions"))
        return refuser(x, 404, "chemin", "chemin inconnu", 0);
    if (!r->corps)
        return refuser(x, 413, "taille", "corps absent ou trop grand", 0);
    *corps = cJSON_Parse(r->corps);
    long long sortie, pire = 0;
    const cJSON *c, *liste = preparer(t->compte, *corps, &sortie, x);
    if (!liste)
        return false;
    cJSON_ArrayForEach(c, liste)
    {
        if (*n == CIBLES_MAX)
            break;
        cibles[*n] = lire_cible(c);
        /* Au pire : un jeton par octet lu, la sortie maximale, et la cible la plus chère. */
        long long prix = (long long)r->longueur * cibles[*n].entree + sortie * cibles[*n].sortie;
        pire = prix > pire ? prix : pire;
        ++*n;
    }
    pthread_mutex_lock(&verrou); /* Vérifier et réserver d'un seul geste : sinon, dix requêtes simultanées verraient le même budget libre. */
    bool admise = quota(t->compte, x) && reserver(t->compte, pire, x);
    pthread_mutex_unlock(&verrou);
    t->reserve = admise ? pire : 0;
    return admise;
}

static void traiter(struct requete *r)
{
    if (!strcmp(r->methode, "GET")) {
        if (!strcmp(r->chemin, "/sante"))
            repondre(r, 200, "application/json", "", "{\"etat\": \"ok\"}", 14);
        else
            couts(r);
        return;
    }
    struct trace t = {.debut = maintenant()};
    struct refus x;
    struct cible cibles[CIBLES_MAX];
    cJSON *corps = NULL;
    int n = 0;
    if (!admettre(r, &t, &corps, cibles, &n, &x)) {
        t.statut = x.code;
        solder(&t);
        repondre_refus(r, &x);
        cJSON_Delete(corps);
        return;
    }
    /* Si le compteur manque, la réservation est facturée : mieux vaut surestimer qu'ignorer. */
    struct appel a = {.client = r, .flux = cJSON_IsTrue(champ(corps, "stream")), .facture = {.cout = t.reserve}};
    long code = essayer(&a, cibles, n, corps);
    t.tentatives = a.tentatives;
    t.cible = a.cible ? a.cible->nom : NULL;
    if (!code)
        refuser(&x, a.tentatives ? 502 : 503, "fournisseurs", "aucun modèle disponible", 1);
    t.statut = code ? (int)code : x.code;
    if (code == 200)
        t.facture = a.facture;
    solder(&t); /* Avant de répondre : un client qui demande aussitôt ses coûts doit y voir cette requête. */
    if (!code) {
        repondre_refus(r, &x);
    } else if (!a.commence) {
        char entetes[256];
        snprintf(entetes, sizeof entetes, "X-Fournisseur: %.64s\r\nX-Tentatives: %d\r\nX-Cout: %lld\r\n", t.cible, t.tentatives, t.facture.cout);
        repondre(r, (int)code, "application/json", entetes, a.recu ? a.recu : "", a.longueur);
    }
    free(a.recu);
    cJSON_Delete(corps);
}

/* ---- Démarrer ---- */

static void charger(const char *chemin)
{
    static char texte[1 << 20];
    FILE *f = fopen(chemin, "rb");
    size_t n = f ? fread(texte, 1, sizeof texte - 1, f) : 0;
    if (f)
        fclose(f);
    texte[n] = '\0';
    config = cJSON_Parse(texte);
    const cJSON *equipe, *alias, *c;
    cJSON_ArrayForEach(equipe, champ(config, "equipes"))
    {
        if (nombre_comptes == EQUIPES_MAX || !chaine(equipe, "cle_sha256"))
            break;
        struct compte *e = &comptes[nombre_comptes++];
        *e = (struct compte){.nom = equipe->string, .cle_sha256 = chaine(equipe, "cle_sha256"), .modeles = champ(equipe, "modeles"), .jour = -1,
                             .budget = llround(reglage(equipe, "budget_jour") * 1e9), .par_minute = (int)reglage(equipe, "requetes_minute")};
        e->arrivees = calloc((size_t)e->par_minute + 1, sizeof *e->arrivees);
        nouveau_jour(e);
    }
    int connus = 0;
    cJSON_ArrayForEach(alias, champ(config, "modeles")) cJSON_ArrayForEach(c, alias)
    {
        if (!chaine(c, "nom") || !chaine(c, "url") || !chaine(c, "modele") || connus == CIBLES_MAX) {
            fputs("configuration : cible incomplète, ou trop de cibles\n", stderr);
            exit(1);
        }
        if (!lire_cible(c).etat)
            etats[connus++].nom = chaine(c, "nom");
    }
    if (!nombre_comptes || !connus) {
        fprintf(stderr, "configuration illisible : %s\n", chemin);
        exit(1);
    }
}

static void annoncer(int port)
{
    printf("gateway prête sur le port %d\n", port);
    fflush(stdout);
}

int main(int n, char **a)
{
    if (n != 2) {
        fputs("Usage : PORT=8100 ./gateway config.json\n", stderr);
        return 1;
    }
    setlocale(LC_CTYPE, "C.UTF-8");
    curl_global_init(CURL_GLOBAL_DEFAULT);
    charger(a[1]);
    const char *hote = getenv("HOTE"), *port = getenv("PORT");
    servir(hote ? hote : "127.0.0.1", port ? atoi(port) : 8100, TAILLE_MAX, annoncer, traiter);
    return 1;
}
