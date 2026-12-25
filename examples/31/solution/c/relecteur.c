/* Un relecteur : il lit une modification, interroge un modèle fichier par fichier, et ne garde que les remarques vérifiables (C17). */
#include <cjson/cJSON.h>
#include <curl/curl.h>
#include <stdarg.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static const char *GRAVITES[] = {"bloquant", "important", "mineur"};
static const char *SECRETS[] = {"secret", "token", "password", "motdepasse", "mot_de_passe", "api_key", "cle_api"};
enum { NB_GRAVITES = 3, NB_SECRETS = 7 };

struct ligne {
    char signe;
    long numero; /* Dans la nouvelle version ; 0 pour une ligne disparue. */
    char *texte;
};

struct fichier {
    char *nom;
    struct ligne *lignes;
    size_t nombre;
};

struct remarque {
    char *fichier, *probleme, *scenario;
    const char *source;
    long ligne;
    int gravite;
    size_t ordre; /* Pour départager deux remarques égales : qsort n'est pas stable. */
};

/* ---- Outils ---- */

static void *verifie(void *place)
{
    if (!place) {
        fputs("mémoire épuisée\n", stderr);
        exit(3);
    }
    return place;
}

/* Agrandit un tableau d'une case. La capacité double : une insertion ne coûte presque rien. */
static void *agrandir(void *tableau, size_t nombre, size_t taille)
{
    if (nombre & (nombre - 1)) /* La place manque seulement aux puissances de deux. */
        return tableau;
    return verifie(realloc(tableau, (nombre ? nombre * 2 : 1) * taille));
}

static char *composer(const char *format, ...)
{
    char *texte = NULL;
    va_list arguments;
    va_start(arguments, format);
    int taille = vasprintf(&texte, format, arguments);
    va_end(arguments);
    return verifie(taille < 0 ? NULL : texte);
}

static bool commence(const char *texte, const char *debut) { return strncmp(texte, debut, strlen(debut)) == 0; }

static bool finit(const char *texte, const char *fin)
{
    size_t n = strlen(texte), m = strlen(fin);
    return n >= m && strcmp(texte + n - m, fin) == 0;
}

static char *tailler(const char *texte)
{
    texte += strspn(texte, " \t\r\n");
    size_t n = strlen(texte);
    while (n && strchr(" \t\r\n", texte[n - 1]))
        n--;
    return verifie(strndup(texte, n));
}

static int rang(const char *gravite)
{
    int i = 0;
    while (i < NB_GRAVITES && strcmp(GRAVITES[i], gravite))
        i++;
    return i;
}

/* Combien d'octets forment le caractère UTF-8 placé ici ? Zéro s'il est mal écrit. */
static size_t caractere(const unsigned char *p)
{
    size_t n = p[0] < 0x80 ? 1 : p[0] >= 0xC2 && p[0] < 0xE0 ? 2 : (p[0] & 0xF0) == 0xE0 ? 3 : p[0] >= 0xF0 && p[0] < 0xF5 ? 4 : 0;
    for (size_t i = 1; i < n; i++)
        if ((p[i] & 0xC0) != 0x80)
            return 0;
    if ((p[0] == 0xE0 && p[1] < 0xA0) || (p[0] == 0xED && p[1] > 0x9F) || (p[0] == 0xF0 && p[1] < 0x90) || (p[0] == 0xF4 && p[1] > 0x8F))
        return 0;
    return n;
}

/* Lit toute l'entrée, et remplace ce qui n'est pas de l'UTF-8 : un vieux fichier ne doit pas casser la demande. */
static char *lire_flux(FILE *flux)
{
    size_t taille = 0, capacite = 4096, lus;
    unsigned char *brut = verifie(malloc(capacite + 4));
    while ((lus = fread(brut + taille, 1, capacite - taille, flux)) > 0)
        if ((taille += lus) == capacite)
            brut = verifie(realloc(brut, (capacite *= 2) + 4));
    memset(brut + taille, 0, 4);
    char *propre = verifie(malloc(taille * 3 + 1)), *ecrit = propre;
    for (size_t i = 0; i < taille;) {
        size_t n = brut[i] ? caractere(brut + i) : 0;
        memcpy(ecrit, n ? (const char *)brut + i : "\xEF\xBF\xBD", n ? n : 3);
        ecrit += n ? n : 3;
        i += n ? n : 1;
    }
    *ecrit = '\0';
    free(brut);
    return propre;
}

/* ---- Lire la modification ---- */

/* « 12,3 » donne un début et une longueur ; « 12 », une longueur d'une ligne. */
static const char *plage(const char *texte, long *debut, long *longueur)
{
    char *fin;
    if (*texte < '0' || *texte > '9')
        return NULL;
    *debut = strtol(texte, &fin, 10), *longueur = 1;
    if (*fin != ',')
        return fin;
    if (fin[1] < '0' || fin[1] > '9')
        return NULL;
    *longueur = strtol(fin + 1, &fin, 10);
    return fin;
}

static bool entete(const char *l, long *ancien, long *numero, long *nouveau)
{
    long debut;
    if (!commence(l, "@@ -") || !(l = plage(l + 4, &debut, ancien)) || !commence(l, " +"))
        return false;
    return (l = plage(l + 2, numero, nouveau)) && commence(l, " @@");
}

/* Suit les compteurs de « @@ », pas l'apparence des lignes. Rend faux, avec une raison, si la modification est illisible. */
static bool lire(char *texte, struct fichier **fichiers, size_t *nombre, char **raison)
{
    long ancien = 0, nouveau = 0, numero = 0, n = 0;
    bool ouvert = false, nommee = strstr(texte, "+++ ") != NULL;
    for (char *l = texte, *suite = texte; suite; l = suite) {
        n++;
        if ((suite = strchr(l, '\n')))
            *suite++ = '\0';
        long a, d, b;
        if (ancien > 0 || nouveau > 0) {
            if (*l == '\\') /* « \ No newline at end of file » */
                continue;
            if (!*l || !strchr("+- ", *l) || (*l == '+' && !nouveau) || (*l == '-' && !ancien)) {
                *raison = composer("ligne %ld : modification coupée", n);
                return false;
            }
            if (ouvert) {
                struct fichier *f = &(*fichiers)[*nombre - 1];
                f->lignes = agrandir(f->lignes, f->nombre, sizeof *f->lignes);
                f->lignes[f->nombre++] = (struct ligne){*l, *l == '-' ? 0 : numero, verifie(strdup(l + 1))};
            }
            ancien -= *l != '+', nouveau -= *l != '-', numero += *l != '-';
        } else if (commence(l, "+++ ")) {
            l += 4;
            l[strcspn(l, "\t")] = '\0';
            ouvert = strcmp(l, "/dev/null") != 0; /* Un fichier supprimé n'a plus rien à relire. */
            if (ouvert) {
                *fichiers = agrandir(*fichiers, *nombre, sizeof **fichiers);
                (*fichiers)[(*nombre)++] = (struct fichier){verifie(strdup(commence(l, "b/") ? l + 2 : l)), NULL, 0};
            }
        } else if (entete(l, &a, &d, &b)) {
            if (!nommee) {
                *raison = composer("ligne %ld : aucun nom de fichier", n);
                return false;
            }
            ancien = a, numero = d, nouveau = b;
        }
    }
    if (ancien > 0 || nouveau > 0) {
        *raison = composer("modification coupée");
        return false;
    }
    return true;
}

/* Rend le texte sans son secret, ou NULL s'il n'en contient pas. Ce qui part chez un fournisseur ne revient pas. */
static char *masquer(const char *texte)
{
    const char *debut = NULL;
    for (int i = 0; i < NB_SECRETS; i++) {
        const char *trouve = strcasestr(texte, SECRETS[i]);
        if (trouve && (!debut || trouve + strlen(SECRETS[i]) < debut))
            debut = trouve + strlen(SECRETS[i]);
    }
    if (!debut || !(debut = strpbrk(debut, "=:")))
        return NULL;
    debut++;
    debut += strspn(debut, " ");
    if (*debut != '"' && *debut != '\'')
        return NULL;
    const char *fin = strchr(debut + 1, *debut);
    if (!fin)
        return NULL;
    int lettres = 0;
    for (const char *p = debut + 1; p < fin; p++)
        lettres += (*p & 0xC0) != 0x80;
    return lettres < 8 ? NULL : composer("%.*s***%s", (int)(debut + 1 - texte), texte, fin);
}

static bool ignore(const char *nom, const cJSON *motifs)
{
    const cJSON *motif;
    cJSON_ArrayForEach(motif, motifs) {
        const char *m = motif->valuestring;
        size_t n = strlen(m);
        if (*m == '*' ? finit(nom, m + 1) : n && m[n - 1] == '*' ? strncmp(nom, m, n - 1) == 0 : strcmp(nom, m) == 0)
            return true;
    }
    return false;
}

/* ---- Interroger ---- */

struct tampon {
    char *octets;
    size_t longueur;
};

static size_t recevoir(char *octets, size_t unite, size_t quantite, void *place)
{
    struct tampon *t = place;
    char *agrandi = realloc(t->octets, t->longueur + unite * quantite + 1);
    if (!agrandi)
        return 0; /* curl arrête alors le transfert. */
    t->octets = agrandi;
    memcpy(t->octets + t->longueur, octets, unite * quantite);
    t->longueur += unite * quantite;
    t->octets[t->longueur] = '\0';
    return unite * quantite;
}

/* Rend le code HTTP, ou 0 si le serveur est injoignable. */
static long envoyer(const char *corps, struct tampon *recu)
{
    const char *base = getenv("LLM_BASE_URL"), *cle = getenv("LLM_API_KEY");
    char *adresse = composer("%s/chat/completions", base ? base : "");
    struct curl_slist *entetes = curl_slist_append(NULL, "Content-Type: application/json");
    if (cle && *cle) {
        char *ligne = composer("Authorization: Bearer %s", cle);
        entetes = curl_slist_append(entetes, ligne);
        free(ligne);
    }
    CURL *client = curl_easy_init();
    curl_easy_setopt(client, CURLOPT_URL, adresse);
    curl_easy_setopt(client, CURLOPT_HTTPHEADER, entetes);
    curl_easy_setopt(client, CURLOPT_POSTFIELDS, corps);
    curl_easy_setopt(client, CURLOPT_WRITEFUNCTION, recevoir);
    curl_easy_setopt(client, CURLOPT_WRITEDATA, recu);
    curl_easy_setopt(client, CURLOPT_TIMEOUT, 120L);
    long code = 0;
    if (curl_easy_perform(client) == CURLE_OK)
        curl_easy_getinfo(client, CURLINFO_RESPONSE_CODE, &code);
    curl_easy_cleanup(client);
    curl_slist_free_all(entetes);
    free(adresse);
    return code;
}

static char *preparer(const cJSON *regles, const struct fichier *f)
{
    char *demande = NULL;
    size_t taille;
    FILE *flux = verifie(open_memstream(&demande, &taille));
    fprintf(flux, "Fichier : %s", f->nom);
    for (size_t i = 0; i < f->nombre; i++) {
        const struct ligne *l = &f->lignes[i];
        char numero[24] = "";
        if (l->numero)
            snprintf(numero, sizeof numero, "%ld", l->numero);
        fprintf(flux, "\n%c %4s| %s", l->signe, numero, l->texte);
    }
    fclose(flux);
    const char *modele = getenv("LLM_MODEL");
    cJSON *corps = cJSON_CreateObject();
    cJSON_AddStringToObject(corps, "model", modele && *modele ? modele : "faux-llm-1");
    cJSON_AddNumberToObject(corps, "temperature", 0);
    cJSON_AddItemToObject(corps, "max_tokens", cJSON_Duplicate(cJSON_GetObjectItem(regles, "jetons"), true));
    cJSON *format = cJSON_AddObjectToObject(corps, "response_format");
    cJSON_AddStringToObject(format, "type", "json_schema");
    cJSON *contrat = cJSON_AddObjectToObject(format, "json_schema");
    cJSON_AddStringToObject(contrat, "name", "revue");
    cJSON_AddTrueToObject(contrat, "strict");
    cJSON_AddItemToObject(contrat, "schema", cJSON_Duplicate(cJSON_GetObjectItem(regles, "schema"), true));
    cJSON *messages = cJSON_AddArrayToObject(corps, "messages");
    const char *roles[] = {"system", "user"}, *contenus[] = {cJSON_GetStringValue(cJSON_GetObjectItem(regles, "consigne")), demande};
    for (int i = 0; i < 2; i++) {
        cJSON *message = cJSON_CreateObject();
        cJSON_AddStringToObject(message, "role", roles[i]);
        cJSON_AddStringToObject(message, "content", contenus[i]);
        cJSON_AddItemToArray(messages, message);
    }
    char *texte = verifie(cJSON_PrintUnformatted(corps));
    cJSON_Delete(corps);
    free(demande);
    return texte;
}

/* Rend les remarques d'une réponse, ou NULL et une raison. */
static cJSON *extraire(const char *recu, char **raison)
{
    cJSON *reponse = cJSON_Parse(recu ? recu : ""), *revue = NULL, *remarques = NULL;
    const cJSON *choix = cJSON_GetArrayItem(cJSON_GetObjectItem(reponse, "choices"), 0);
    const char *fin = cJSON_GetStringValue(cJSON_GetObjectItem(choix, "finish_reason"));
    const char *contenu = cJSON_GetStringValue(cJSON_GetObjectItem(cJSON_GetObjectItem(choix, "message"), "content"));
    if (choix && (!fin || strcmp(fin, "stop")))
        *raison = composer("réponse coupée");
    else if (contenu && (revue = cJSON_Parse(contenu)) && cJSON_IsArray(cJSON_GetObjectItem(revue, "remarques")))
        remarques = cJSON_DetachItemFromObject(revue, "remarques");
    else
        *raison = composer("réponse illisible");
    cJSON_Delete(revue);
    cJSON_Delete(reponse);
    return remarques;
}

/* Un second essai si le serveur est occupé, jamais trois. */
static cJSON *demander(const cJSON *regles, const struct fichier *f, int *appels, char **raison)
{
    char *corps = preparer(regles, f);
    cJSON *remarques = NULL;
    for (int essai = 1; essai <= 2; essai++) {
        struct tampon recu = {0};
        ++*appels;
        long code = envoyer(corps, &recu);
        free(*raison);
        *raison = NULL;
        if (code == 200)
            remarques = extraire(recu.octets, raison);
        else
            *raison = code ? composer("HTTP %ld", code) : composer("serveur injoignable");
        free(recu.octets);
        if (code && code != 429 && code < 500)
            break;
    }
    free(corps);
    return remarques;
}

/* ---- Vérifier : une remarque se mérite ---- */

/* Rend la raison d'écarter la remarque, ou NULL. Le numéro de ligne est corrigé au passage. */
static const char *verifier(const cJSON *regles, const cJSON *brute, const struct fichier *f, struct remarque *r)
{
    const cJSON *ligne = cJSON_GetObjectItem(brute, "ligne");
    const char *citation = cJSON_GetStringValue(cJSON_GetObjectItem(brute, "citation")), *gravite = cJSON_GetStringValue(cJSON_GetObjectItem(brute, "gravite"));
    const char *probleme = cJSON_GetStringValue(cJSON_GetObjectItem(brute, "probleme")), *scenario = cJSON_GetStringValue(cJSON_GetObjectItem(brute, "scenario"));
    if (cJSON_IsNumber(ligne) && ligne->valuedouble > -1e9 && ligne->valuedouble < 1e9 && (long)ligne->valuedouble == ligne->valuedouble)
        r->ligne = (long)ligne->valuedouble;
    if (!r->ligne || !citation || !probleme || !scenario || !gravite || (r->gravite = rang(gravite)) == NB_GRAVITES)
        return "mal formée";
    if (!scenario[strspn(scenario, " \t\r\n")]) /* « Ce serait mieux autrement » n'est pas un défaut. */
        return "sans scénario";
    char *cherchee = tailler(citation);
    long seule = 0;
    size_t places = 0;
    bool juste = false;
    for (size_t i = 0; i < f->nombre; i++) {
        const struct ligne *l = &f->lignes[i];
        if (l->signe == '-' || !*cherchee || !strstr(l->texte, cherchee))
            continue;
        places++;
        seule = l->numero;
        juste |= l->numero == r->ligne;
    }
    free(cherchee);
    if (!juste) { /* Les modèles comptent mal, mais recopient bien : la citation corrige le numéro. */
        if (places != 1)
            return places ? "citation ambiguë" : "citation introuvable";
        r->ligne = seule;
    }
    if (r->gravite > rang(cJSON_GetStringValue(cJSON_GetObjectItem(regles, "gravite_min"))))
        return "sous le seuil";
    r->probleme = verifie(strdup(probleme));
    r->scenario = verifie(strdup(scenario));
    return NULL;
}

static int comparer(const void *a, const void *b)
{
    const struct remarque *x = a, *y = b;
    int ordre = x->gravite - y->gravite;
    if (!ordre)
        ordre = strcmp(x->fichier, y->fichier);
    if (!ordre)
        ordre = (x->ligne > y->ligne) - (x->ligne < y->ligne);
    return ordre ? ordre : (x->ordre > y->ordre) - (x->ordre < y->ordre);
}

static void ecarter(cJSON *liste, const char *fichier, long ligne, const char *raison)
{
    cJSON *ecart = cJSON_CreateObject();
    cJSON_AddStringToObject(ecart, "fichier", fichier);
    if (ligne >= 0)
        cJSON_AddNumberToObject(ecart, "ligne", (double)ligne);
    cJSON_AddStringToObject(ecart, "raison", raison);
    cJSON_AddItemToArray(liste, ecart);
}

struct bilan {
    struct remarque *gardees;
    size_t nombre;
    cJSON *ecartees, *non_relus;
    int appels;
};

static void garder(struct bilan *b, struct remarque r)
{
    b->gardees = agrandir(b->gardees, b->nombre, sizeof r);
    r.ordre = b->nombre;
    b->gardees[b->nombre++] = r;
}

static void relire_fichier(const cJSON *regles, struct fichier *f, struct bilan *b)
{
    bool change = false;
    for (size_t i = 0; i < f->nombre; i++) {
        struct ligne *l = &f->lignes[i];
        char *propre = masquer(l->texte);
        change |= l->signe != ' ';
        if (!propre)
            continue;
        free(l->texte);
        l->texte = propre;
        if (l->signe == '+') /* Une règle suffit : on ne demande pas à un modèle ce qu'un programme sait. */
            garder(b, (struct remarque){f->nom, verifie(strdup("secret écrit dans le code")), verifie(strdup("quiconque lit le dépôt peut s'en servir")), "regle", l->numero, 0, 0});
    }
    if (!change)
        return;
    char *raison = NULL;
    cJSON *brutes = demander(regles, f, &b->appels, &raison);
    if (!brutes)
        ecarter(b->non_relus, f->nom, -1, raison);
    free(raison);
    const cJSON *brute;
    cJSON_ArrayForEach(brute, brutes) {
        struct remarque r = {.fichier = f->nom, .source = "modele"};
        const char *ecart = verifier(regles, brute, f, &r);
        if (ecart)
            ecarter(b->ecartees, f->nom, r.ligne, ecart);
        else
            garder(b, r);
    }
    cJSON_Delete(brutes);
}

/* Trie, retire les doublons, limite le nombre, et affiche. Rend le code de sortie. */
static int conclure(const cJSON *regles, struct bilan *b)
{
    int maximum = cJSON_GetObjectItem(regles, "maximum")->valueint, retenues = 0;
    bool bloque = false;
    cJSON *sortie = cJSON_CreateObject(), *finales = cJSON_CreateArray();
    if (b->nombre)
        qsort(b->gardees, b->nombre, sizeof *b->gardees, comparer);
    for (size_t i = 0; i < b->nombre; i++) {
        const struct remarque *r = &b->gardees[i];
        /* Un doublon peut avoir une autre gravité : il n'est donc pas toujours juste avant. */
        bool vue = false;
        for (size_t j = 0; j < i && !vue; j++)
            vue = b->gardees[j].ligne == r->ligne && strcmp(b->gardees[j].fichier, r->fichier) == 0;
        if (vue || (retenues >= maximum && r->gravite > 0)) {
            ecarter(b->ecartees, r->fichier, r->ligne, vue ? "doublon" : "au-delà du maximum");
            continue;
        }
        retenues++;
        bloque |= r->gravite == 0;
        cJSON *finale = cJSON_CreateObject();
        cJSON_AddStringToObject(finale, "fichier", r->fichier);
        cJSON_AddNumberToObject(finale, "ligne", (double)r->ligne);
        cJSON_AddStringToObject(finale, "gravite", GRAVITES[r->gravite]);
        cJSON_AddStringToObject(finale, "probleme", r->probleme);
        cJSON_AddStringToObject(finale, "scenario", r->scenario);
        cJSON_AddStringToObject(finale, "source", r->source);
        cJSON_AddItemToArray(finales, finale);
    }
    bool incomplet = cJSON_GetArraySize(b->non_relus) > 0;
    cJSON_AddStringToObject(sortie, "verdict", bloque ? "bloquer" : incomplet ? "incomplet" : retenues ? "commenter" : "rien");
    cJSON_AddItemToObject(sortie, "remarques", finales);
    cJSON_AddItemToObject(sortie, "ecartees", b->ecartees);
    cJSON_AddItemToObject(sortie, "non_relus", b->non_relus);
    cJSON_AddNumberToObject(sortie, "appels", b->appels);
    char *texte = verifie(cJSON_PrintUnformatted(sortie));
    puts(texte);
    free(texte);
    cJSON_Delete(sortie);
    return bloque || incomplet;
}

int main(void)
{
    const char *chemin = getenv("REGLES");
    FILE *source = chemin ? fopen(chemin, "r") : NULL;
    char *brut = source ? lire_flux(source) : NULL;
    cJSON *regles = brut ? cJSON_Parse(brut) : NULL;
    if (source)
        fclose(source);
    free(brut);
    if (!regles) {
        fputs("REGLES : fichier de règles illisible\n", stderr);
        return 2;
    }
    curl_global_init(CURL_GLOBAL_DEFAULT);
    char *texte = lire_flux(stdin), *raison = NULL;
    struct fichier *fichiers = NULL;
    size_t nombre = 0;
    int code = 2;
    if (lire(texte, &fichiers, &nombre, &raison)) {
        struct bilan b = {NULL, 0, cJSON_CreateArray(), cJSON_CreateArray(), 0};
        for (size_t i = 0; i < nombre; i++)
            if (!ignore(fichiers[i].nom, cJSON_GetObjectItem(regles, "ignorer")))
                relire_fichier(regles, &fichiers[i], &b);
        code = conclure(regles, &b);
        for (size_t i = 0; i < b.nombre; i++) {
            free(b.gardees[i].probleme);
            free(b.gardees[i].scenario);
        }
        free(b.gardees);
    } else {
        fprintf(stderr, "%s\n", raison);
    }
    for (size_t i = 0; i < nombre; i++) {
        for (size_t j = 0; j < fichiers[i].nombre; j++)
            free(fichiers[i].lignes[j].texte);
        free(fichiers[i].lignes);
        free(fichiers[i].nom);
    }
    free(fichiers);
    free(raison);
    free(texte);
    cJSON_Delete(regles);
    curl_global_cleanup();
    return code;
}
