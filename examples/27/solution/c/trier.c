/* Prépare un jeu d'entraînement : une ligne annotée en entrée, une conversation ou un refus en sortie, puis un bilan. */
#define _GNU_SOURCE
#include <cjson/cJSON.h>
#include <errno.h>
#include <locale.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define CODES 12
#define TOURNURES_MIN 3
#define CONSIGNE "Sort one server log line. Reply with one JSON object only."

static const char *const codes[CODES] = {"S1", "S2", "R1", "R2", "R3", "A1", "A2", "P1", "P2", "C1", "B1", "N0"};
static const char *const secrets[] = {"password=", "passwd=", "token=", "secret=", "api_key=", "authorization: bearer "};

static void *verifie(void *p)
{
    if (!p)
        abort();
    return p;
}

/* FNV-1a, 32 bits : la même valeur dans tous les langages, et d'une année à l'autre. */
static uint32_t empreinte(const char *s)
{
    uint32_t h = 0x811C9DC5u;
    for (; *s; s++)
        h = (h ^ (unsigned char)*s) * 0x01000193u;
    return h;
}

/* ---- Une table de textes, qui grandit avant d'être pleine ---- */

struct case_ { char *cle; int code; long nombre; };
struct table { struct case_ *cases; size_t taille, prises; };

static struct case_ *chercher(const struct table *t, const char *cle)
{
    size_t i = empreinte(cle) % t->taille;
    while (t->cases[i].cle && strcmp(t->cases[i].cle, cle))
        i = (i + 1) % t->taille;
    return &t->cases[i];
}

static bool contient(const struct table *t, const char *cle)
{
    return t->taille && chercher(t, cle)->cle;
}

/* Rend la case de cette clé, créée au besoin avec nombre = 0. */
static struct case_ *placer(struct table *t, const char *cle)
{
    if (2 * (t->prises + 1) > t->taille) {
        struct table grande = {verifie(calloc(2 * t->taille + 64, sizeof *t->cases)), 2 * t->taille + 64, t->prises};
        for (size_t i = 0; i < t->taille; i++)
            if (t->cases[i].cle)
                *chercher(&grande, t->cases[i].cle) = t->cases[i];
        free(t->cases);
        *t = grande;
    }
    struct case_ *c = chercher(t, cle);
    if (!c->cle) {
        c->cle = verifie(strdup(cle));
        t->prises++;
    }
    return c;
}

static void vider(struct table *t)
{
    for (size_t i = 0; i < t->taille; i++)
        free(t->cases[i].cle);
    free(t->cases);
}

/* ---- Lire un exemple ---- */

struct exemple { const char *ligne, *reste, *cible, *urgence; int code; };

static const char *texte(const cJSON *objet, const char *cle)
{
    return cJSON_GetStringValue(cJSON_GetObjectItemCaseSensitive(objet, cle));
}

/* Un vrai texte UTF-8, non vide, sans caractère de contrôle. */
static bool simple(const char *s)
{
    if (!s || !*s || mbstowcs(NULL, s, 0) == (size_t)-1)
        return false;
    for (; *s; s++)
        if ((unsigned char)*s < ' ' || *s == 0x7f)
            return false;
    return true;
}

static const char *urgence(int code, const char *ligne)
{
    return !strcmp(codes[code], "N0") ? "none" : !strncmp(ligne, "prod-", 5) ? "high" : "low";
}

static void minuscules(char *s)
{
    for (; *s; s++)
        if (*s >= 'A' && *s <= 'Z')
            *s += 'a' - 'A';
}

static bool secret(const char *ligne)
{
    char *bas = verifie(strdup(ligne));
    bool trouve = false;
    minuscules(bas);
    for (size_t i = 0; i < sizeof secrets / sizeof *secrets; i++)
        trouve = trouve || strstr(bas, secrets[i]);
    free(bas);
    return trouve;
}

/* Ce qui reste quand on retire ce qui varie : la machine, la cible et les nombres. À libérer. */
static char *tournure(const char *ligne, const char *cible)
{
    const char *s = strchr(ligne, ' ') + 1;
    size_t n = strlen(cible);
    char *sortie = verifie(malloc(3 * strlen(s) + 1)), *o = sortie; /* Au pire, une lettre devient « {c} ». */
    while (*s)
        if (n && !strncmp(s, cible, n)) {
            o = stpcpy(o, "{c}");
            s += n;
        } else {
            *o++ = *s++;
        }
    *o = 0;
    minuscules(sortie);
    char *e = sortie;
    for (o = sortie; *o; o++) { /* Une suite de chiffres devient un seul zéro. */
        bool chiffre = *o >= '0' && *o <= '9';
        if (!chiffre || o == sortie || o[-1] < '0' || o[-1] > '9' )
            *e++ = *o;
    }
    *e = 0;
    for (e = sortie; *e; e++)
        if (*e >= '0' && *e <= '9')
            *e = '0';
    return sortie;
}

/* Renvoie NULL, ou le nom du premier défaut trouvé. */
static const char *lire(const cJSON *json, struct exemple *e)
{
    if (!cJSON_IsObject(json))
        return "json";
    const cJSON *fiche = cJSON_GetObjectItemCaseSensitive(json, "fiche");
    const char *code = texte(fiche, "code");
    e->ligne = texte(json, "ligne");
    e->cible = texte(fiche, "target");
    e->urgence = texte(fiche, "urgency");
    if (!simple(e->ligne) || !(e->reste = strchr(e->ligne, ' ')) || !cJSON_IsObject(fiche) || cJSON_GetArraySize(fiche) != 3 || !simple(code) || !simple(e->cible) || !simple(e->urgence))
        return "champ";
    for (e->code = 0; e->code < CODES && strcmp(codes[e->code], code); e->code++)
        ;
    return e->code == CODES                                  ? "code"
           : strcmp(e->urgence, urgence(e->code, e->ligne)) ? "urgence"
           : !strstr(e->reste + 1, e->cible)                ? "cible" /* Apprendre à recopier, jamais à inventer. */
           : secret(e->ligne)                               ? "secret"
                                                            : NULL;
}

/* ---- Trier ---- */

struct tri { struct table interdites, lignes, tournures; long maximum, minimum, exemples[CODES], formes[CODES], entrainement, validation; };

static void ecrire(cJSON *objet)
{
    char *s = verifie(cJSON_PrintUnformatted(objet));
    puts(s);
    free(s);
    cJSON_Delete(objet);
}

static void message(cJSON *liste, const char *role, const char *contenu)
{
    cJSON *m = cJSON_CreateObject();
    cJSON_AddStringToObject(m, "role", role);
    cJSON_AddStringToObject(m, "content", contenu);
    cJSON_AddItemToArray(liste, m);
}

/* La réponse à apprendre, avec ses espaces. À libérer. Le contrôle a déjà exclu les caractères invisibles. */
static char *reponse(const struct exemple *e)
{
    char *cible = verifie(malloc(2 * strlen(e->cible) + 1)), *o = cible, *r;
    for (const char *s = e->cible; *s; s++) {
        if (*s == '"' || *s == '\\')
            *o++ = '\\';
        *o++ = *s;
    }
    *o = 0;
    if (asprintf(&r, "{\"code\": \"%s\", \"target\": \"%s\", \"urgency\": \"%s\"}", codes[e->code], cible, e->urgence) < 0)
        abort();
    free(cible);
    return r;
}

static void garder(struct tri *t, const struct exemple *e, const char *forme, long numero)
{
    struct case_ *c = placer(&t->tournures, forme);
    bool validation = empreinte(forme) % 5 == 0;
    placer(&t->lignes, e->ligne);
    c->code = e->code;
    c->nombre++;
    if (validation) {
        t->validation++;
    } else {
        t->entrainement++;
        t->exemples[e->code]++;
        t->formes[e->code] += c->nombre == 1;
    }
    cJSON *r = cJSON_CreateObject();
    char *contenu = reponse(e);
    cJSON_AddNumberToObject(r, "ligne", numero);
    cJSON_AddStringToObject(r, "part", validation ? "validation" : "entrainement");
    cJSON_AddStringToObject(r, "tournure", forme);
    cJSON *m = cJSON_AddArrayToObject(r, "messages");
    message(m, "system", CONSIGNE);
    message(m, "user", e->ligne);
    message(m, "assistant", contenu);
    free(contenu);
    ecrire(r);
}

static const char *examiner(struct tri *t, const cJSON *json, long numero)
{
    struct exemple e;
    const char *defaut = lire(json, &e);
    if (defaut)
        return defaut;
    char *forme = tournure(e.ligne, e.cible);
    const struct case_ *vue = contient(&t->tournures, forme) ? chercher(&t->tournures, forme) : NULL;
    if (contient(&t->interdites, forme))
        defaut = "fuite";
    else if (contient(&t->lignes, e.ligne))
        defaut = "doublon";
    else if (vue && vue->code != e.code)
        defaut = "contradiction";
    else if ((vue ? vue->nombre : 0) == t->maximum)
        defaut = "trop";
    else
        garder(t, &e, forme, numero);
    free(forme);
    return defaut;
}

static const char *etat(const struct tri *t)
{
    bool insuffisant = false, monotone = false;
    for (int c = 0; c < CODES; c++) {
        insuffisant = insuffisant || t->exemples[c] < t->minimum;
        monotone = monotone || t->formes[c] < TOURNURES_MIN;
    }
    return !(t->entrainement + t->validation) ? "vide" : insuffisant ? "insuffisant" : monotone ? "monotone" : "pret";
}

static void trier(struct tri *t)
{
    long lues = 0;
    char *ligne = NULL;
    size_t taille = 0;
    cJSON *refus = cJSON_CreateObject();
    while (getline(&ligne, &taille, stdin) > 0) {
        cJSON *json = cJSON_ParseWithOpts(ligne, NULL, true);
        const char *defaut = examiner(t, json, ++lues);
        cJSON_Delete(json);
        if (!defaut)
            continue;
        cJSON *n = cJSON_GetObjectItemCaseSensitive(refus, defaut), *r = cJSON_CreateObject();
        if (n)
            cJSON_SetNumberValue(n, n->valuedouble + 1);
        else
            cJSON_AddNumberToObject(refus, defaut, 1);
        cJSON_AddNumberToObject(r, "ligne", lues);
        cJSON_AddStringToObject(r, "refus", defaut);
        ecrire(r);
    }
    free(ligne);
    cJSON *tout = cJSON_CreateObject(), *b = cJSON_AddObjectToObject(tout, "bilan");
    cJSON_AddNumberToObject(b, "lues", lues);
    cJSON_AddNumberToObject(b, "gardees", t->entrainement + t->validation);
    cJSON_AddItemToObject(b, "refus", refus);
    cJSON_AddNumberToObject(b, "entrainement", t->entrainement);
    cJSON_AddNumberToObject(b, "validation", t->validation);
    cJSON *par_code = cJSON_AddObjectToObject(b, "codes");
    for (int c = 0; c < CODES; c++) {
        cJSON *x = cJSON_AddObjectToObject(par_code, codes[c]);
        cJSON_AddNumberToObject(x, "exemples", t->exemples[c]);
        cJSON_AddNumberToObject(x, "tournures", t->formes[c]);
    }
    cJSON_AddStringToObject(b, "etat", etat(t));
    ecrire(tout);
}

static bool du_test(const char *chemin, struct table *interdites)
{
    if (!chemin || !*chemin)
        return true;
    FILE *f = fopen(chemin, "r");
    char *ligne = NULL;
    size_t taille = 0;
    bool bon = f;
    while (bon && getline(&ligne, &taille, f) > 0) {
        cJSON *json = cJSON_ParseWithOpts(ligne, NULL, true);
        const char *l = texte(json, "ligne"), *cible = texte(cJSON_GetObjectItemCaseSensitive(json, "fiche"), "target");
        bon = l && cible && strchr(l, ' ');
        if (bon) {
            char *forme = tournure(l, cible);
            placer(interdites, forme);
            free(forme);
        }
        cJSON_Delete(json);
    }
    free(ligne);
    if (f)
        fclose(f);
    return bon;
}

static bool entier(const char *nom, long *valeur)
{
    const char *s = getenv(nom);
    char *fin;
    if (!s)
        return true;
    errno = 0;
    *valeur = strtol(s, &fin, 10);
    return !errno && fin != s && !*fin;
}

int main(void)
{
    struct tri t = {.maximum = 20, .minimum = 10};
    setlocale(LC_CTYPE, "C.UTF-8"); /* Pour que mbstowcs refuse un UTF-8 abîmé. */
    bool bon = du_test(getenv("TEST"), &t.interdites) && entier("MAX", &t.maximum) && entier("MIN", &t.minimum);
    if (bon)
        trier(&t);
    else
        fputs("jeu de test ou réglage illisible\n", stderr);
    vider(&t.interdites);
    vider(&t.lignes);
    vider(&t.tournures);
    return bon ? 0 : 2;
}
