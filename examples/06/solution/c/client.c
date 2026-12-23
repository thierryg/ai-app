/* Client de discussion portable : flux, reprise prudente, sortie validée, deux formats d'API. */
#define _POSIX_C_SOURCE 200809L
#include <cjson/cJSON.h>
#include <ctype.h>
#include <curl/curl.h>
#include <errno.h>
#include <limits.h>
#include <stdarg.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

#define CONSIGNE                                                                                              \
    "Extrais l'incident décrit par le message. Champs : service, gravite (basse, moyenne ou haute), hote et " \
    "port. Mets null si le message ne donne pas l'information."

/* Texte extensible, toujours terminé par un octet nul dès le premier ajout. */
struct texte {
    char *octets;
    size_t longueur, capacite;
};

enum fin { INCONNUE, COMPLET, LONGUEUR, REFUS };
static const char *const NOMS_FIN[] = {"inconnue", "complet", "longueur", "refus"};

struct format;

/* Ce que le programme connaît d'une réponse, quel que soit le fournisseur. */
struct reponse {
    struct texte texte;
    enum fin fin;
    int entree, sortie;
    bool terminee;
};

/* État de la lecture : les paquets du réseau n'ont aucun rapport avec les lignes. */
struct lecture {
    const struct format *format;
    CURL *client;
    struct texte ligne, donnees;
    bool afficher, en_erreur;
    struct reponse *reponse;
};

/* Une table de fonctions par API : l'équivalent en C d'une interface. */
struct format {
    const char *nom, *chemin;
    struct curl_slist *(*entetes)(const char *cle);
    cJSON *(*corps)(const char *modele, int maximum, const char *question, const cJSON *schema);
    bool (*lire)(const char *donnees, struct reponse *r, struct lecture *l);
};

static void ajouter(struct texte *t, const char *octets, size_t longueur)
{
    if (t->longueur + longueur + 1 > t->capacite) {
        size_t capacite = (t->longueur + longueur + 1) * 2;
        char *nouveaux = realloc(t->octets, capacite);
        if (!nouveaux) {
            fputs("erreur : mémoire insuffisante\n", stderr);
            exit(1);
        }
        t->octets = nouveaux;
        t->capacite = capacite;
    }
    memcpy(t->octets + t->longueur, octets, longueur);
    t->longueur += longueur;
    t->octets[t->longueur] = '\0';
}

static const char *variable(const char *nom, const char *defaut)
{
    const char *valeur = getenv(nom);
    return valeur && *valeur ? valeur : defaut;
}

static int reglage(const char *nom, int defaut)
{
    char *fin;
    const char *texte = variable(nom, "");
    errno = 0;
    long n = strtol(texte, &fin, 10);
    return !*texte || *fin || errno || n < 0 || n > INT_MAX ? defaut : (int)n;
}

static const cJSON *champ(const cJSON *objet, const char *nom)
{
    return cJSON_GetObjectItemCaseSensitive(objet, nom); /* Accepte un objet nul et rend alors NULL. */
}

static const char *chaine(const cJSON *objet, const char *nom)
{
    const char *valeur = cJSON_GetStringValue(champ(objet, nom));
    return valeur ? valeur : "";
}

static int nombre(const cJSON *objet, const char *nom)
{
    const cJSON *valeur = champ(objet, nom);
    return cJSON_IsNumber(valeur) ? valeur->valueint : 0;
}

/* Affiche et conserve un nouveau morceau. */
static void recevoir(const char *morceau, struct lecture *l)
{
    if (!*morceau)
        return;
    ajouter(&l->reponse->texte, morceau, strlen(morceau));
    if (l->afficher) {
        fputs(morceau, stdout);
        fflush(stdout);
    }
}

static void message(cJSON *liste, const char *role, const char *contenu)
{
    cJSON *m = cJSON_CreateObject();
    cJSON_AddStringToObject(m, "role", role);
    cJSON_AddStringToObject(m, "content", contenu);
    cJSON_AddItemToArray(liste, m);
}

/* ---- Format « chat completions » ---- */

static struct curl_slist *entetes_openai(const char *cle)
{
    char ligne[1024];
    if (!*cle || snprintf(ligne, sizeof ligne, "Authorization: Bearer %s", cle) >= (int)sizeof ligne)
        return NULL;
    return curl_slist_append(NULL, ligne);
}

static cJSON *corps_openai(const char *modele, int maximum, const char *question, const cJSON *schema)
{
    cJSON *corps = cJSON_CreateObject();
    cJSON_AddStringToObject(corps, "model", modele);
    cJSON_AddNumberToObject(corps, "max_completion_tokens", maximum);
    cJSON_AddTrueToObject(corps, "stream");
    cJSON_AddTrueToObject(cJSON_AddObjectToObject(corps, "stream_options"), "include_usage");
    cJSON *messages = cJSON_AddArrayToObject(corps, "messages");
    if (schema) {
        message(messages, "system", CONSIGNE);
        cJSON *format = cJSON_AddObjectToObject(corps, "response_format");
        cJSON_AddStringToObject(format, "type", "json_schema");
        cJSON *enveloppe = cJSON_AddObjectToObject(format, "json_schema");
        cJSON_AddStringToObject(enveloppe, "name", "sortie");
        cJSON_AddTrueToObject(enveloppe, "strict");
        cJSON_AddItemToObject(enveloppe, "schema", cJSON_Duplicate(schema, true));
    }
    message(messages, "user", question);
    const char *effort = variable("LLM_REASONING_EFFORT", "");
    if (*effort)
        cJSON_AddStringToObject(corps, "reasoning_effort", effort);
    return corps;
}

/* Renvoie faux si l'événement est illisible ou signale une erreur. */
static bool lire_openai(const char *donnees, struct reponse *r, struct lecture *l)
{
    if (strcmp(donnees, "[DONE]") == 0)
        return r->terminee = true;
    cJSON *bloc = cJSON_Parse(donnees);
    const cJSON *erreur = champ(bloc, "error"), *usage = champ(bloc, "usage");
    bool valable = cJSON_IsObject(bloc) && (!erreur || cJSON_IsNull(erreur));
    if (valable) {
        if (cJSON_IsObject(usage)) {
            r->entree = nombre(usage, "prompt_tokens");
            r->sortie = nombre(usage, "completion_tokens");
        }
        const cJSON *choix = cJSON_GetArrayItem(champ(bloc, "choices"), 0); /* NULL dans le bloc de consommation. */
        const cJSON *delta = champ(choix, "delta");
        const char *raison = chaine(choix, "finish_reason");
        if (*raison && r->fin != REFUS)
            r->fin = !strcmp(raison, "stop")             ? COMPLET
                     : !strcmp(raison, "length")         ? LONGUEUR
                     : !strcmp(raison, "content_filter") ? REFUS
                                                         : INCONNUE;
        if (*chaine(delta, "refusal"))
            r->fin = REFUS;
        recevoir(chaine(delta, "content"), l);
    }
    cJSON_Delete(bloc);
    return valable;
}

/* ---- Format « messages » ---- */

static struct curl_slist *entetes_anthropic(const char *cle)
{
    char ligne[1024];
    struct curl_slist *liste = curl_slist_append(NULL, "anthropic-version: 2026-10-21");
    if (*cle && snprintf(ligne, sizeof ligne, "x-api-key: %s", cle) < (int)sizeof ligne)
        liste = curl_slist_append(liste, ligne);
    return liste;
}

static cJSON *corps_anthropic(const char *modele, int maximum, const char *question, const cJSON *schema)
{
    cJSON *corps = cJSON_CreateObject();
    cJSON_AddStringToObject(corps, "model", modele);
    cJSON_AddNumberToObject(corps, "max_tokens", maximum);
    cJSON_AddTrueToObject(corps, "stream");
    message(cJSON_AddArrayToObject(corps, "messages"), "user", question);
    if (schema) {
        cJSON_AddStringToObject(corps, "system", CONSIGNE);
        cJSON *format = cJSON_AddObjectToObject(cJSON_AddObjectToObject(corps, "output_config"), "format");
        cJSON_AddStringToObject(format, "type", "json_schema");
        cJSON_AddItemToObject(format, "schema", cJSON_Duplicate(schema, true));
    }
    return corps;
}

static bool lire_anthropic(const char *donnees, struct reponse *r, struct lecture *l)
{
    cJSON *bloc = cJSON_Parse(donnees);
    const char *genre = chaine(bloc, "type");
    const cJSON *delta = champ(bloc, "delta");
    bool valable = cJSON_IsObject(bloc) && strcmp(genre, "error") != 0;
    if (!valable) {
        ; /* L'appelant arrête la lecture. */
    } else if (!strcmp(genre, "message_start")) { /* Les jetons relus dans le cache sont comptés à part. */
        const cJSON *usage = champ(champ(bloc, "message"), "usage");
        r->entree = nombre(usage, "input_tokens") + nombre(usage, "cache_read_input_tokens") +
                    nombre(usage, "cache_creation_input_tokens");
    } else if (!strcmp(genre, "content_block_delta")) {
        recevoir(chaine(delta, "text"), l);
    } else if (!strcmp(genre, "message_delta")) {
        const char *raison = chaine(delta, "stop_reason");
        r->sortie = nombre(champ(bloc, "usage"), "output_tokens");
        r->fin = !strcmp(raison, "end_turn") || !strcmp(raison, "stop_sequence") ? COMPLET
                 : !strcmp(raison, "max_tokens")                                 ? LONGUEUR
                 : !strcmp(raison, "refusal")                                    ? REFUS
                                                                                 : INCONNUE;
    } else if (!strcmp(genre, "message_stop")) {
        r->terminee = true;
    } /* « ping » et les types inconnus sont ignorés. */
    cJSON_Delete(bloc);
    return valable;
}

static const struct format FORMATS[] = {
    {"openai", "/chat/completions", entetes_openai, corps_openai, lire_openai},
    {"anthropic", "/messages", entetes_anthropic, corps_anthropic, lire_anthropic},
};

/* ---- Réseau ---- */

/* Traite une ligne SSE complète. Une ligne vide termine l'événement. */
static bool traiter_ligne(struct lecture *l)
{
    const char *ligne = l->ligne.octets;
    size_t longueur = l->ligne.longueur;
    bool valable = true;
    if (longueur && ligne[longueur - 1] == '\r')
        longueur--;
    if (longueur >= 5 && !memcmp(ligne, "data:", 5)) {
        size_t debut = longueur > 5 && ligne[5] == ' ' ? 6 : 5;
        if (l->donnees.longueur)
            ajouter(&l->donnees, "\n", 1);
        ajouter(&l->donnees, ligne + debut, longueur - debut);
    } else if (!longueur && l->donnees.longueur) {
        valable = l->format->lire(l->donnees.octets, l->reponse, l);
        l->donnees.longueur = 0;
    }
    l->ligne.longueur = 0;
    return valable;
}

/* Appelée par curl à chaque paquet. Rendre un autre nombre que « total » arrête le transfert. */
static size_t recevoir_paquet(char *paquet, size_t unite, size_t quantite, void *contexte)
{
    struct lecture *l = contexte;
    size_t total = unite * quantite;
    long code = 0;
    curl_easy_getinfo(l->client, CURLINFO_RESPONSE_CODE, &code);
    if (code != 200)
        return total; /* Le corps d'une erreur n'est pas un flux d'événements. */
    for (size_t i = 0; i < total;) {
        const char *fin = memchr(paquet + i, '\n', total - i);
        size_t morceau = fin ? (size_t)(fin - paquet) - i : total - i;
        ajouter(&l->ligne, paquet + i, morceau);
        i += morceau + (fin != NULL);
        if (fin && !traiter_ligne(l)) {
            l->en_erreur = true;
            return 0;
        }
        if (l->reponse->terminee)
            return 0;
    }
    return total;
}

enum issue { REUSSIE, PASSAGERE, DEFINITIVE };

/* Un seul essai. Remplit « r » au fil du flux, et « minimum » avec l'attente demandée, en secondes. */
static enum issue essayer(const struct format *format, const char *corps, bool afficher, struct reponse *r,
                          char *motif, size_t taille, double *minimum)
{
    char adresse[2048];
    snprintf(adresse, sizeof adresse, "%s%s", variable("LLM_BASE_URL", ""), format->chemin);
    CURL *client = curl_easy_init();
    struct lecture l = {.format = format, .client = client, .afficher = afficher, .reponse = r};
    struct curl_slist *entetes = format->entetes(variable("LLM_API_KEY", ""));
    entetes = curl_slist_append(entetes, "Content-Type: application/json");
    curl_easy_setopt(client, CURLOPT_URL, adresse);
    curl_easy_setopt(client, CURLOPT_HTTPHEADER, entetes);
    curl_easy_setopt(client, CURLOPT_POSTFIELDS, corps);
    curl_easy_setopt(client, CURLOPT_WRITEFUNCTION, recevoir_paquet);
    curl_easy_setopt(client, CURLOPT_WRITEDATA, &l);
    curl_easy_setopt(client, CURLOPT_TIMEOUT, (long)reglage("DELAI_S", 120));
    CURLcode retour = curl_easy_perform(client);

    long code = 0;
    curl_off_t attente = 0;
    struct curl_header *entete = NULL;
    curl_easy_getinfo(client, CURLINFO_RESPONSE_CODE, &code);
    curl_easy_getinfo(client, CURLINFO_RETRY_AFTER, &attente);
    bool interdit = curl_easy_header(client, "x-should-retry", 0, CURLH_HEADER, -1, &entete) == CURLHE_OK &&
                    !strcmp(entete->value, "false");
    *minimum = (double)attente;
    enum issue issue = PASSAGERE;
    if (r->terminee) { /* Nous avons arrêté curl nous-mêmes : son code d'erreur est sans objet. */
        issue = REUSSIE;
    } else if (code && code != 200) {
        snprintf(motif, taille, "HTTP %ld", code);
        if (interdit || (code != 429 && code < 500))
            issue = DEFINITIVE;
    } else {
        snprintf(motif, taille, "%s", l.en_erreur ? "erreur signalée dans le flux"
                                      : retour    ? curl_easy_strerror(retour)
                                                  : "flux interrompu");
    }
    curl_slist_free_all(entetes);
    curl_easy_cleanup(client);
    free(l.ligne.octets);
    free(l.donnees.octets);
    return issue;
}

/* ---- Validation ---- */

/* Renvoie NULL si l'incident est valable, sinon la raison. Le schéma du serveur ne suffit pas. */
static const char *defaut(const cJSON *objet)
{
    const cJSON *hote = champ(objet, "hote"), *port = champ(objet, "port");
    if (!cJSON_IsObject(objet) || cJSON_GetArraySize(objet) != 4 || !champ(objet, "service") ||
        !champ(objet, "gravite") || !hote || !port)
        return "les quatre champs attendus, et eux seuls, doivent être présents";
    const char *service = chaine(objet, "service"), *gravite = chaine(objet, "gravite");
    while (isspace((unsigned char)*service))
        service++;
    if (!*service)
        return "service : texte non vide attendu";
    if (strcmp(gravite, "basse") && strcmp(gravite, "moyenne") && strcmp(gravite, "haute"))
        return "gravite : valeur inconnue";
    if (!cJSON_IsNull(hote) && !cJSON_IsString(hote))
        return "hote : texte ou null attendu";
    /* cJSON range tous les nombres dans un double : 1.5 deviendrait 1 sans cette comparaison. */
    if (!cJSON_IsNull(port) && !(cJSON_IsNumber(port) && port->valuedouble == port->valueint &&
                                 port->valueint >= 1 && port->valueint <= 65535))
        return "port : entier de 1 à 65535 ou null attendu";
    return NULL;
}

static int signaler(int code, const char *modele, ...)
{
    va_list valeurs;
    va_start(valeurs, modele);
    vfprintf(stderr, modele, valeurs);
    va_end(valeurs);
    fputc('\n', stderr);
    return code;
}

static int conclure(const struct reponse *r, bool extraire)
{
    signaler(0, "fin=%s entree=%d sortie=%d", NOMS_FIN[r->fin], r->entree, r->sortie);
    if (!extraire) {
        putchar('\n');
        return r->fin == REFUS ? 4 : 0;
    }
    if (r->fin != COMPLET)
        return signaler(4, "erreur : réponse incomplète ou refusée");
    /* Le dernier argument exige que rien ne suive l'objet. */
    cJSON *objet = cJSON_ParseWithOpts(r->texte.octets ? r->texte.octets : "", NULL, true);
    const char *raison = objet ? defaut(objet) : "JSON illisible";
    char *ligne = raison ? NULL : cJSON_PrintUnformatted(objet);
    if (ligne)
        puts(ligne);
    cJSON_free(ligne);
    cJSON_Delete(objet);
    return raison ? signaler(4, "erreur : sortie invalide, %s", raison) : 0;
}

static struct texte lire_tout(FILE *fichier)
{
    struct texte t = {0};
    char tampon[4096];
    ajouter(&t, "", 0);
    for (size_t n; (n = fread(tampon, 1, sizeof tampon, fichier)) > 0;)
        ajouter(&t, tampon, n);
    while (t.longueur && isspace((unsigned char)t.octets[t.longueur - 1]))
        t.octets[--t.longueur] = '\0';
    return t;
}

static int discuter_ou_extraire(const struct format *format, const cJSON *schema)
{
    struct texte question = lire_tout(stdin);
    cJSON *objet = format->corps(variable("LLM_MODEL", "faux-llm-1"), reglage("LLM_MAX_JETONS", 4096),
                                 question.octets, schema);
    char *corps = cJSON_PrintUnformatted(objet), motif[256] = "";
    cJSON_Delete(objet);
    free(question.octets);
    int essais = reglage("ESSAIS", 3), code = -1;
    double pleine = reglage("ATTENTE_MS", 500) / 1000.0;
    srand((unsigned)time(NULL) ^ (unsigned)clock());
    for (int essai = 1; code < 0; essai++, pleine *= 2) {
        struct reponse r = {0};
        double minimum = 0;
        enum issue issue = essayer(format, corps, !schema, &r, motif, sizeof motif, &minimum);
        if (issue == REUSSIE) {
            code = conclure(&r, schema != NULL);
        } else if (!schema && r.texte.longueur) { /* Un texte déjà lu par quelqu'un ne se rejoue pas. */
            code = signaler(3, "\nerreur : réponse interrompue, %s", motif);
        } else if (issue == DEFINITIVE || essai >= essais) {
            code = signaler(1, "erreur : %s", motif);
        } else {
            double attente = pleine * (0.5 + 0.5 * rand() / RAND_MAX);
            attente = attente > minimum ? attente : minimum;
            struct timespec t = {.tv_sec = (time_t)attente};
            t.tv_nsec = (long)((attente - (double)t.tv_sec) * 1e9);
            nanosleep(&t, NULL);
        }
        free(r.texte.octets);
    }
    cJSON_free(corps);
    return code;
}

int main(int argc, char **argv)
{
    const struct format *format = NULL;
    for (size_t i = 0; i < sizeof FORMATS / sizeof *FORMATS; i++)
        if (!strcmp(variable("LLM_API", "openai"), FORMATS[i].nom))
            format = &FORMATS[i];
    bool extraire = argc == 3 && !strcmp(argv[1], "extraire");
    bool discuter = argc == 2 && !strcmp(argv[1], "discuter");
    if ((!extraire && !discuter) || !format || !*variable("LLM_BASE_URL", ""))
        return signaler(2, "erreur : usage : LLM_BASE_URL=… client discuter | extraire schema.json");
    cJSON *schema = NULL;
    if (extraire) {
        FILE *fichier = fopen(argv[2], "r");
        if (fichier) {
            struct texte contenu = lire_tout(fichier);
            schema = cJSON_Parse(contenu.octets);
            free(contenu.octets);
            fclose(fichier);
        }
        if (!schema)
            return signaler(2, "erreur : schéma illisible");
    }
    curl_global_init(CURL_GLOBAL_DEFAULT);
    int code = discuter_ou_extraire(format, schema);
    curl_global_cleanup();
    cJSON_Delete(schema);
    return code;
}
