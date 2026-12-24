/* La mémoire d'un agent, dans un seul fichier SQLite : conversations, missions reprenables, faits datés, effacement.
 *
 * ./memoire base.sqlite      une opération JSON par ligne en entrée, une réponse JSON par ligne en sortie */
#define _POSIX_C_SOURCE 200809L
#include <cjson/cJSON.h>
#include <cjson/cJSON_Utils.h>
#include <curl/curl.h>
#include <sqlite3.h>
#include <stdarg.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static const char SCHEMA[] =
    "PRAGMA journal_mode = WAL;"
    "PRAGMA synchronous = FULL;"  /* Une ligne validée survit à une coupure de courant. */
    "PRAGMA secure_delete = ON;"  /* Effacer remplit de zéros, au lieu de marquer « libre ». */
    "CREATE TABLE IF NOT EXISTS messages (utilisateur TEXT, fil TEXT, numero INTEGER, role TEXT, texte TEXT, jour INTEGER, PRIMARY KEY (utilisateur, fil, numero));"
    "CREATE TABLE IF NOT EXISTS resumes  (utilisateur TEXT, fil TEXT, jusqua INTEGER, texte TEXT, PRIMARY KEY (utilisateur, fil));"
    "CREATE TABLE IF NOT EXISTS faits    (utilisateur TEXT, sujet TEXT, valeur TEXT, source TEXT, debut INTEGER, fin INTEGER, PRIMARY KEY (utilisateur, sujet, debut));"
    "CREATE TABLE IF NOT EXISTS etapes   (utilisateur TEXT, mission TEXT, numero INTEGER, appel TEXT, resultat TEXT, PRIMARY KEY (utilisateur, mission, numero));";
static const char *const TABLES[] = {"messages", "resumes", "faits", "etapes"};

static sqlite3 *base;

/* ---- SQLite ---- */

static _Noreturn void abandonner(const char *raison)
{
    fprintf(stderr, "arrêt : %s\n", raison); /* Une base en erreur ne se devine pas : on s'arrête, le fichier reste cohérent. */
    exit(1);
}

/* Les valeurs ne passent jamais dans le texte SQL. types : une lettre par « ? », s pour un texte, i pour un entier long. */
static sqlite3_stmt *preparer(const char *sql, const char *types, ...)
{
    sqlite3_stmt *r;
    if (sqlite3_prepare_v2(base, sql, -1, &r, NULL) != SQLITE_OK)
        abandonner(sqlite3_errmsg(base));
    va_list valeurs;
    va_start(valeurs, types);
    for (int i = 0; types[i]; i++) {
        if (types[i] == 's')
            sqlite3_bind_text(r, i + 1, va_arg(valeurs, const char *), -1, SQLITE_TRANSIENT);
        else
            sqlite3_bind_int64(r, i + 1, va_arg(valeurs, long long));
    }
    va_end(valeurs);
    return r;
}

static bool ligne(sqlite3_stmt *r)
{
    int code = sqlite3_step(r);
    if (code != SQLITE_ROW && code != SQLITE_DONE)
        abandonner(sqlite3_errmsg(base));
    return code == SQLITE_ROW;
}

/* Exécute une instruction sans résultat, et rend le nombre de lignes touchées. */
static int executer(sqlite3_stmt *r)
{
    while (ligne(r))
        ;
    sqlite3_finalize(r);
    return sqlite3_changes(base);
}

static const char *colonne(sqlite3_stmt *r, int n)
{
    const unsigned char *texte = sqlite3_column_text(r, n);
    return texte ? (const char *)texte : "";
}

static void instruction(const char *sql)
{
    if (sqlite3_exec(base, sql, NULL, NULL, NULL) != SQLITE_OK)
        abandonner(sqlite3_errmsg(base));
}

/* ---- JSON ---- */

static const char *texte(const cJSON *d, const char *nom)
{
    return cJSON_GetStringValue(cJSON_GetObjectItemCaseSensitive(d, nom));
}

static long long entier(const cJSON *d, const char *nom)
{
    return (long long)cJSON_GetNumberValue(cJSON_GetObjectItemCaseSensitive(d, nom));
}

static cJSON *erreur(const char *raison)
{
    cJSON *r = cJSON_CreateObject();
    cJSON_AddStringToObject(r, "erreur", raison);
    return r;
}

/* ---- Conversations ---- */

static cJSON *ecrire(const cJSON *d)
{
    const char *qui = texte(d, "utilisateur"), *fil = texte(d, "fil");
    instruction("BEGIN IMMEDIATE");
    /* Les messages résumés ont pu être oubliés : on ne réutilise pas leur numéro. */
    sqlite3_stmt *r = preparer("SELECT max(coalesce((SELECT max(numero) FROM messages WHERE utilisateur = ?1 AND fil = ?2), 0),"
                               " coalesce((SELECT jusqua FROM resumes WHERE utilisateur = ?1 AND fil = ?2), 0)) + 1", "ss", qui, fil);
    ligne(r);
    long long numero = sqlite3_column_int64(r, 0);
    sqlite3_finalize(r);
    executer(preparer("INSERT INTO messages VALUES (?, ?, ?, ?, ?, ?)", "ssissi", qui, fil, numero, texte(d, "role"), texte(d, "texte"), entier(d, "jour")));
    instruction("COMMIT");
    cJSON *s = cJSON_CreateObject();
    cJSON_AddNumberToObject(s, "numero", (double)numero);
    return s;
}

static cJSON *resumer(const cJSON *d)
{
    executer(preparer("INSERT INTO resumes VALUES (?, ?, ?, ?) ON CONFLICT DO UPDATE SET jusqua = excluded.jusqua, texte = excluded.texte", "ssis",
                      texte(d, "utilisateur"), texte(d, "fil"), entier(d, "jusqua"), texte(d, "texte")));
    cJSON *s = cJSON_CreateObject();
    cJSON_AddTrueToObject(s, "resume");
    return s;
}

/* Le résumé d'abord, puis les derniers messages entiers qui tiennent dans la place restante. */
static cJSON *contexte(const cJSON *d)
{
    const char *qui = texte(d, "utilisateur"), *fil = texte(d, "fil");
    long long jusqua = 0, place = entier(d, "octets"), laisses = 0;
    cJSON *s = cJSON_CreateObject(), *messages = cJSON_CreateArray();
    sqlite3_stmt *r = preparer("SELECT jusqua, texte FROM resumes WHERE utilisateur = ? AND fil = ?", "ss", qui, fil);
    bool connu = ligne(r);
    if (connu) {
        jusqua = sqlite3_column_int64(r, 0);
        place -= sqlite3_column_bytes(r, 1);
    }
    cJSON_AddStringToObject(s, "resume", connu ? colonne(r, 1) : "");
    sqlite3_finalize(r);
    r = preparer("SELECT numero, role, texte FROM messages WHERE utilisateur = ? AND fil = ? AND numero > ? ORDER BY numero DESC", "ssi", qui, fil, jusqua);
    for (bool plein = false; ligne(r);) {
        connu = true;
        place -= sqlite3_column_bytes(r, 2); /* Des octets, pas des lettres. */
        plein = plein || place < 0;          /* Après le premier refus, plus rien n'entre : pas de trou dans la conversation. */
        if (plein) {
            laisses++;
            continue;
        }
        cJSON *m = cJSON_CreateObject();
        cJSON_AddNumberToObject(m, "numero", sqlite3_column_double(r, 0));
        cJSON_AddStringToObject(m, "role", colonne(r, 1));
        cJSON_AddStringToObject(m, "texte", colonne(r, 2));
        cJSON_InsertItemInArray(messages, 0, m);
    }
    sqlite3_finalize(r);
    cJSON_AddItemToObject(s, "messages", messages);
    cJSON_AddNumberToObject(s, "laisses", (double)laisses);
    if (connu)
        return s;
    cJSON_Delete(s);
    return erreur("fil inconnu"); /* Même réponse pour le fil d'un autre : ne rien révéler. */
}

/* ---- Faits datés ---- */

/* Un fait n'est jamais écrasé : l'ancien reçoit une date de fin. Un fait arrivé en retard prend sa place dans le passé. */
static cJSON *retenir(const cJSON *d)
{
    const char *qui = texte(d, "utilisateur"), *sujet = texte(d, "sujet"), *valeur = texte(d, "valeur"), *source = texte(d, "source"), *effet = "nouveau";
    long long jour = entier(d, "jour");
    instruction("BEGIN IMMEDIATE");
    sqlite3_stmt *r = preparer("SELECT debut, valeur, source FROM faits WHERE utilisateur = ? AND sujet = ? AND debut <= ? ORDER BY debut DESC LIMIT 1", "ssi", qui, sujet, jour);
    long long debut = 0;
    if (ligne(r)) {
        debut = sqlite3_column_int64(r, 0);
        effet = !strcmp(colonne(r, 1), valeur) ? "deja su"
            : !strcmp(colonne(r, 2), "utilisateur") && strcmp(source, "utilisateur") ? "refuse" : "remplace"; /* Une page web ne corrige pas la personne. */
    }
    sqlite3_finalize(r);
    if (!strcmp(effet, "remplace"))
        executer(preparer("UPDATE faits SET fin = ? WHERE utilisateur = ? AND sujet = ? AND debut = ?", "issi", jour, qui, sujet, debut));
    if (!strcmp(effet, "remplace") || !strcmp(effet, "nouveau"))
        executer(preparer("INSERT INTO faits VALUES (?1, ?2, ?3, ?4, ?5, (SELECT min(debut) FROM faits WHERE utilisateur = ?1 AND sujet = ?2 AND debut > ?5))"
                          " ON CONFLICT DO UPDATE SET valeur = excluded.valeur, source = excluded.source, fin = excluded.fin", "ssssi", qui, sujet, valeur, source, jour));
    instruction("COMMIT");
    cJSON *s = cJSON_CreateObject();
    cJSON_AddStringToObject(s, "effet", effet);
    return s;
}

static bool lettre(char c) /* Les octets au-delà de 127 appartiennent à une lettre accentuée : ils comptent. */
{
    return (unsigned char)c >= 0x80 || (c >= '0' && c <= '9') || ((c | 32) >= 'a' && (c | 32) <= 'z');
}

/* Avance jusqu'au prochain mot d'au moins quatre octets. Rend sa longueur, ou 0 à la fin. */
static size_t mot(const char **p)
{
    for (size_t n;; *p += n) {
        while (**p && !lettre(**p))
            ++*p;
        for (n = 0; (*p)[n] && lettre((*p)[n]); n++)
            ;
        if (n == 0 || n >= 4)
            return n;
    }
}

static bool contient(const char *phrase, const char *fin, const char *cherche, size_t n)
{
    for (size_t m; (m = mot(&phrase)) && (!fin || phrase < fin); phrase += m)
        if (m == n && !sqlite3_strnicmp(phrase, cherche, (int)n))
            return true;
    return false;
}

static int communs(const char *question, const char *phrase)
{
    int total = 0;
    for (const char *p = question; ; ) {
        size_t n = mot(&p);
        if (!n)
            return total;
        total += !contient(question, p, p, n) && contient(phrase, NULL, p, n); /* Un mot répété dans la question ne compte qu'une fois. */
        p += n;
    }
}

struct souvenir {
    int communs;
    long long debut;
    cJSON *fait;
};

static int comparer(const void *a, const void *b)
{
    const struct souvenir *x = a, *y = b;
    if (x->communs != y->communs)
        return y->communs - x->communs;
    if (x->debut != y->debut)
        return x->debut < y->debut ? 1 : -1;
    return strcmp(texte(x->fait, "sujet"), texte(y->fait, "sujet"));
}

/* Les faits vrais ce jour-là, qui partagent un mot avec la question. Jamais ceux d'un autre utilisateur. */
static cJSON *rappeler(const cJSON *d)
{
    struct souvenir *trouves = NULL;
    size_t n = 0;
    long long jour = entier(d, "jour"), limite = entier(d, "limite");
    sqlite3_stmt *r = preparer("SELECT sujet, valeur, source, debut, sujet || ' ' || valeur FROM faits WHERE utilisateur = ? AND debut <= ? AND (fin IS NULL OR fin > ?)",
                               "sii", texte(d, "utilisateur"), jour, jour);
    while (ligne(r)) {
        int c = communs(texte(d, "question"), colonne(r, 4));
        if (!c)
            continue;
        struct souvenir *plus = realloc(trouves, (n + 1) * sizeof *trouves);
        if (!plus)
            abandonner("mémoire insuffisante");
        trouves = plus;
        cJSON *f = cJSON_CreateObject();
        cJSON_AddStringToObject(f, "sujet", colonne(r, 0));
        cJSON_AddStringToObject(f, "valeur", colonne(r, 1));
        cJSON_AddStringToObject(f, "source", colonne(r, 2));
        cJSON_AddNumberToObject(f, "depuis", sqlite3_column_double(r, 3));
        trouves[n++] = (struct souvenir){c, sqlite3_column_int64(r, 3), f};
    }
    sqlite3_finalize(r);
    if (n)
        qsort(trouves, n, sizeof *trouves, comparer);
    cJSON *s = cJSON_CreateObject(), *souvenirs = cJSON_AddArrayToObject(s, "souvenirs");
    for (size_t i = 0; i < n; i++) {
        if ((long long)i < limite)
            cJSON_AddItemToArray(souvenirs, trouves[i].fait);
        else
            cJSON_Delete(trouves[i].fait);
    }
    free(trouves);
    return s;
}

/* ---- Missions reprenables ---- */

struct recu {
    char *octets;
    size_t longueur;
};

static size_t recevoir(char *octets, size_t unite, size_t nombre, void *contexte)
{
    struct recu *t = contexte;
    char *plus = realloc(t->octets, t->longueur + unite * nombre + 1);
    if (!plus)
        return 0;
    t->octets = plus;
    memcpy(t->octets + t->longueur, octets, unite * nombre);
    t->longueur += unite * nombre;
    t->octets[t->longueur] = '\0';
    return unite * nombre;
}

/* Rend le résultat de l'outil, ou NULL s'il n'a pas répondu. Chaque morceau de la clé est encodé à part :
 * sinon, « a/b » et « c » vaudraient « a » et « b/c ». */
static cJSON *appeler(const cJSON *etape, const char *qui, const char *mission, long long numero)
{
    const char *serveur = getenv("OUTILS_URL");
    CURL *client = curl_easy_init();
    char *a = curl_easy_escape(client, qui, 0), *b = curl_easy_escape(client, mission, 0), *outil = curl_easy_escape(client, texte(etape, "outil"), 0);
    char *entete = sqlite3_mprintf("Idempotency-Key: %s/%s/%lld", a, b, numero), *url = sqlite3_mprintf("%s/outils/%s", serveur ? serveur : "", outil);
    char *corps = cJSON_PrintUnformatted(cJSON_GetObjectItemCaseSensitive(etape, "arguments"));
    struct curl_slist *entetes = curl_slist_append(curl_slist_append(NULL, "Content-Type: application/json"), entete);
    struct recu recu = {0};
    long code = 0;
    curl_easy_setopt(client, CURLOPT_URL, url);
    curl_easy_setopt(client, CURLOPT_HTTPHEADER, entetes);
    curl_easy_setopt(client, CURLOPT_POSTFIELDS, corps);
    curl_easy_setopt(client, CURLOPT_TIMEOUT, 30L);
    curl_easy_setopt(client, CURLOPT_WRITEFUNCTION, recevoir);
    curl_easy_setopt(client, CURLOPT_WRITEDATA, &recu);
    if (curl_easy_perform(client) == CURLE_OK)
        curl_easy_getinfo(client, CURLINFO_RESPONSE_CODE, &code);
    cJSON *resultat = code == 200 && recu.octets ? cJSON_Parse(recu.octets) : NULL;
    free(recu.octets);
    free(corps);
    sqlite3_free(entete);
    sqlite3_free(url);
    curl_free(a);
    curl_free(b);
    curl_free(outil);
    curl_slist_free_all(entetes);
    curl_easy_cleanup(client);
    return resultat;
}

/* Le même appel doit toujours donner le même texte, quel que soit l'ordre des champs. */
static void trier(cJSON *objet)
{
    if (cJSON_IsObject(objet))
        cJSONUtils_SortObjectCaseSensitive(objet);
    cJSON *enfant;
    cJSON_ArrayForEach(enfant, objet) trier(enfant);
}

/* L'intention est écrite AVANT l'action, le résultat APRÈS. Entre les deux, une coupure laisse une étape douteuse :
 * on la redemande, avec la même clé. */
static cJSON *mission(const cJSON *d)
{
    const char *qui = texte(d, "utilisateur"), *nom = texte(d, "mission"), *refus = NULL;
    int executees = 0, reprises = 0;
    long long numero = 0;
    cJSON *resultats = cJSON_CreateArray(), *etape;
    cJSON_ArrayForEach(etape, cJSON_GetObjectItemCaseSensitive(d, "etapes")) {
        if (!texte(etape, "outil") || !cJSON_IsObject(cJSON_GetObjectItemCaseSensitive(etape, "arguments"))) {
            refus = "demande invalide";
            break;
        }
        numero++;
        trier(etape);
        char *appel = cJSON_PrintUnformatted(etape);
        sqlite3_stmt *r = preparer("SELECT appel, resultat FROM etapes WHERE utilisateur = ? AND mission = ? AND numero = ?", "ssi", qui, nom, numero);
        bool connue = ligne(r), faite = connue && sqlite3_column_type(r, 1) != SQLITE_NULL;
        if (connue && strcmp(colonne(r, 0), appel))
            refus = "cette mission existe déjà, avec d'autres étapes";
        else if (faite)
            cJSON_AddItemToArray(resultats, cJSON_Parse(colonne(r, 1)));
        sqlite3_finalize(r);
        if (!refus && !faite) {
            if (connue)
                reprises++;
            else
                executer(preparer("INSERT INTO etapes VALUES (?, ?, ?, ?, NULL)", "ssis", qui, nom, numero, appel));
            cJSON *resultat = appeler(etape, qui, nom, numero);
            if (resultat) {
                char *rendu = cJSON_PrintUnformatted(resultat);
                executer(preparer("UPDATE etapes SET resultat = ? WHERE utilisateur = ? AND mission = ? AND numero = ?", "sssi", rendu, qui, nom, numero));
                free(rendu);
                cJSON_AddItemToArray(resultats, resultat);
                executees++;
            } else {
                refus = "outil injoignable";
            }
        }
        free(appel);
        if (refus)
            break;
    }
    if (refus) {
        cJSON_Delete(resultats);
        return erreur(refus);
    }
    cJSON *s = cJSON_CreateObject();
    cJSON_AddItemToObject(s, "resultats", resultats);
    cJSON_AddNumberToObject(s, "executees", executees);
    cJSON_AddNumberToObject(s, "reprises", reprises);
    return s;
}

/* ---- Oublier et effacer ---- */

/* La durée de conservation : les vieux messages partent, pour tout le monde. Les faits et les résumés restent. */
static cJSON *expirer(const cJSON *d)
{
    cJSON *s = cJSON_CreateObject();
    cJSON_AddNumberToObject(s, "oublies", executer(preparer("DELETE FROM messages WHERE jour < ?", "i", entier(d, "jour") - entier(d, "duree"))));
    return s;
}

/* Toutes les tables, puis le journal de SQLite : après cela, le fichier ne contient plus un octet de cette personne. */
static cJSON *effacer(const cJSON *d)
{
    cJSON *s = cJSON_CreateObject(), *comptes = cJSON_AddObjectToObject(s, "effaces");
    instruction("BEGIN IMMEDIATE");
    for (size_t i = 0; i < sizeof TABLES / sizeof *TABLES; i++) {
        char sql[96]; /* Un nom de table ne peut pas être un « ? ». Il vient de notre liste, jamais de la demande. */
        snprintf(sql, sizeof sql, "DELETE FROM %s WHERE utilisateur = ?", TABLES[i]);
        cJSON_AddNumberToObject(comptes, TABLES[i], executer(preparer(sql, "s", texte(d, "utilisateur"))));
    }
    instruction("COMMIT");
    sqlite3_stmt *r = preparer("PRAGMA wal_checkpoint(TRUNCATE)", "");
    ligne(r);
    cJSON_AddBoolToObject(s, "complet", !sqlite3_column_int(r, 0)); /* Un autre programme lit encore ? Le journal garde alors des traces. */
    sqlite3_finalize(r);
    return s;
}

/* ---- Aiguillage ---- */

/* Les champs attendus sont vérifiés ici, une fois : s texte, i entier, l liste. Les fonctions peuvent ensuite s'y fier. */
static const struct {
    const char *nom, *champs;
    cJSON *(*fonction)(const cJSON *);
} OPERATIONS[] = {
    {"ecrire", "s:utilisateur s:fil s:role s:texte i:jour", ecrire},
    {"resumer", "s:utilisateur s:fil i:jusqua s:texte", resumer},
    {"contexte", "s:utilisateur s:fil i:octets", contexte},
    {"retenir", "s:utilisateur s:sujet s:valeur s:source i:jour", retenir},
    {"rappeler", "s:utilisateur s:question i:jour i:limite", rappeler},
    {"mission", "s:utilisateur s:mission l:etapes", mission},
    {"expirer", "i:jour i:duree", expirer},
    {"effacer", "s:utilisateur", effacer},
};

static bool valide(const cJSON *d, const char *champs)
{
    char nom[32];
    for (int lus; sscanf(champs, " %*c:%31s%n", nom, &lus) == 1; champs += lus) {
        const cJSON *v = cJSON_GetObjectItemCaseSensitive(d, nom);
        char type = champs[strspn(champs, " ")];
        double n = cJSON_IsNumber(v) ? v->valuedouble : 0;
        if (type == 's' ? !cJSON_IsString(v) : type == 'l' ? !cJSON_IsArray(v) : !cJSON_IsNumber(v) || n < -9e15 || n > 9e15)
            return false;
    }
    return true;
}

static cJSON *traiter(const cJSON *d)
{
    const char *nom = texte(d, "op");
    if (!nom)
        return erreur("demande invalide");
    for (size_t i = 0; i < sizeof OPERATIONS / sizeof *OPERATIONS; i++)
        if (!strcmp(nom, OPERATIONS[i].nom))
            return valide(d, OPERATIONS[i].champs) ? OPERATIONS[i].fonction(d) : erreur("demande invalide");
    return erreur("opération inconnue");
}

int main(int nombre, char **arguments)
{
    if (nombre != 2 || sqlite3_open(arguments[1], &base) != SQLITE_OK)
        abandonner("usage : ./memoire base.sqlite");
    instruction(SCHEMA);
    curl_global_init(CURL_GLOBAL_DEFAULT);
    char *entree = NULL;
    size_t capacite = 0;
    while (getline(&entree, &capacite, stdin) > 0) {
        cJSON *d = cJSON_Parse(entree), *s = traiter(d);
        char *rendu = cJSON_PrintUnformatted(s);
        puts(rendu);
        fflush(stdout);
        free(rendu);
        cJSON_Delete(s);
        cJSON_Delete(d);
    }
    free(entree);
    sqlite3_close(base);
    curl_global_cleanup();
}
