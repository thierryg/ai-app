// La recette d'un projet : chaque exigence a-t-elle une preuve, récente, mesurée sur la version que l'on livre ?
// Lit le dossier en JSON sur l'entrée standard. Rend une ligne par exigence, menace et décision, puis le verdict.
//
// Mémoire : le dossier lu garde tous les textes jusqu'à la fin. Les états sont écrits dans l'exigence elle-même.
#include <cjson/cJSON.h>
#include <locale.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

enum { GRAVE = 15 };                                               // Vraisemblance x gravité : au-delà, personne ne peut accepter seul.

static char *REFUS;                                                // NULL : le dossier est bien rempli.

static void *tenu(void *p)
{
    if (!p) {
        fputs("mémoire épuisée\n", stderr);
        exit(3);
    }
    return p;
}

#define refuser(...) (REFUS || asprintf(&REFUS, __VA_ARGS__) >= 0 ? false : (tenu(NULL), false))

static const cJSON *champ(const cJSON *o, const char *nom) { return cJSON_GetObjectItemCaseSensitive(o, nom); }
static const char *chaine(const cJSON *o, const char *nom) { return cJSON_GetStringValue(champ(o, nom)); }
static long nombre(const cJSON *o, const char *nom) { return (long)champ(o, nom)->valuedouble; }
static bool egal(const cJSON *o, const char *nom, const char *v) { return !strcmp(chaine(o, nom), v); }

// ---- Le contrôle de chaque champ ----
static bool texte(const cJSON *v) { return cJSON_IsString(v) && *v->valuestring; }

static bool borne(const cJSON *v, double bas, double haut)         // La borne d'abord : convertir un nombre trop grand est indéfini.
{
    return cJSON_IsNumber(v) && v->valuedouble >= bas && v->valuedouble <= haut && v->valuedouble == (double)(long)v->valuedouble;
}

// Le nombre de jours depuis le 1er mars de l'an 0, ou -1. Mars en tête : le 29 février tombe en fin d'année.
static long jour(const cJSON *v)
{
    if (!cJSON_IsString(v) || strlen(v->valuestring) != 10 || strspn(v->valuestring, "0123456789") != 4 || strspn(v->valuestring + 5, "0123456789") != 2
        || strspn(v->valuestring + 8, "0123456789") != 2 || v->valuestring[4] != '-' || v->valuestring[7] != '-')
        return -1;
    long a = atol(v->valuestring), m = atol(v->valuestring + 5);
    const long j = atol(v->valuestring + 8), bissextile = a % 4 == 0 && (a % 100 || a % 400 == 0);
    if (a < 1 || m < 1 || m > 12 || j < 1 || j > (m == 2 ? 28 + bissextile : 30 + (m + (m > 7)) % 2))
        return -1;
    a -= m < 3;
    m = m < 3 ? m + 9 : m - 3;
    return 365 * a + a / 4 - a / 100 + a / 400 + (153 * m + 2) / 5 + j;
}

typedef struct {
    const char *nom, *genre;                                       // t : texte ; r : texte ou rien ; b : booléen ; j : jour ; e : entier ; p : parmi ; n : nombres ; l : textes.
    double bas, haut;
    const char *choix;
} regle;

static bool juste(const regle *r, const cJSON *v)
{
    const cJSON *x;
    switch (*r->genre) {
    case 't': return texte(v);
    case 'r': return cJSON_IsNull(v) || cJSON_IsString(v);
    case 'b': return cJSON_IsBool(v);
    case 'j': return jour(v) >= 0;
    case 'e': return borne(v, r->bas, r->haut);
    case 'p': {
        char cle[16];
        return texte(v) && snprintf(cle, sizeof cle, "|%s|", v->valuestring) < (int)sizeof cle && !strchr(v->valuestring, '|') && strstr(r->choix, cle);
    }
    case 'n':
        cJSON_ArrayForEach(x, v)
            if (!borne(x, 0, 1e12))
                return false;
        return cJSON_IsArray(v) && v->child;
    default:
        cJSON_ArrayForEach(x, v)
            if (!texte(x))
                return false;
        return cJSON_IsArray(v);
    }
}

static const regle GLOBALES[] = {{"commit", "t", 0, 0, 0}, {"jour", "j", 0, 0, 0}, {"validite_jours", "e", 0, 3650, 0}, {0}};
static const struct {
    const char *nom, *cite, *dans;                                 // Le champ qui désigne autre chose, et la liste où le chercher.
    regle regles[6];
} GENRES[] = {
    {"preuves", 0, 0, {{"id", "t", 0, 0, 0}, {"commit", "t", 0, 0, 0}, {"jour", "j", 0, 0, 0}, {"calcul", "p", 0, 0, "|p50|p95|max|min|somme|part|"}, {"valeurs", "n", 0, 0, 0}}},
    {"exigences", "preuve", "preuves", {{"id", "t", 0, 0, 0}, {"bloquante", "b", 0, 0, 0}, {"sens", "p", 0, 0, "|max|min|"}, {"seuil", "e", 0, 1e15, 0}, {"preuve", "r", 0, 0, 0}}},
    {"menaces", "exigence", "exigences", {{"id", "t", 0, 0, 0}, {"vraisemblance", "e", 1, 5, 0}, {"gravite", "e", 1, 5, 0}, {"exigence", "r", 0, 0, 0}, {"acceptee_par", "r", 0, 0, 0}}},
    {"decisions", "exigences", "exigences", {{"id", "t", 0, 0, 0}, {"ecartes", "l", 0, 0, 0}, {"exigences", "l", 0, 0, 0}}},
};

static bool champs(const cJSON *o, const regle *r, const char *ou)
{
    for (; r->nom; r++) {
        const cJSON *v = champ(o, r->nom);
        if (!v || !juste(r, v))
            return refuser("champ invalide : %s%s", ou, r->nom);
    }
    return true;
}

// Cherche jusqu'à « fin » exclue : NULL pour toute la liste.
static cJSON *trouver(const cJSON *liste, const char *id, const cJSON *fin)
{
    for (cJSON *o = liste->child; o && o != fin; o = o->next)
        if (egal(o, "id", id))
            return o;
    return NULL;
}

static bool connu(const cJSON *dossier, const char *dans, const cJSON *id)
{
    return cJSON_IsNull(id) || trouver(champ(dossier, dans), id->valuestring, NULL) || refuser("inconnu : %s", id->valuestring);
}

// Le premier défaut arrête tout : un dossier mal rempli ne reçoit pas de note.
static bool controler(const cJSON *dossier)
{
    if (!cJSON_IsObject(dossier))
        return refuser("illisible");
    if (!champs(dossier, GLOBALES, ""))
        return false;
    for (size_t g = 0; g < sizeof GENRES / sizeof *GENRES; g++) {
        const cJSON *liste = champ(dossier, GENRES[g].nom), *o, *c;
        if (!cJSON_IsArray(liste))
            return refuser("champ invalide : %s", GENRES[g].nom);
        int i = 0;
        cJSON_ArrayForEach(o, liste) {
            char ou[40];
            snprintf(ou, sizeof ou, "%s[%d].", GENRES[g].nom, i++);
            if (!cJSON_IsObject(o))
                return refuser("champ invalide : %.*s", (int)strlen(ou) - 1, ou);
            if (!champs(o, GENRES[g].regles, ou))
                return false;
            if (trouver(liste, chaine(o, "id"), o))
                return refuser("double : %s", chaine(o, "id"));
            if (!GENRES[g].cite)
                continue;
            const cJSON *cite = champ(o, GENRES[g].cite);
            if (!cJSON_IsArray(cite) && !connu(dossier, GENRES[g].dans, cite))
                return false;
            if (cJSON_IsArray(cite))
                cJSON_ArrayForEach(c, cite)
                    if (!connu(dossier, GENRES[g].dans, c))
                        return false;
        }
    }
    return champ(dossier, "exigences")->child || refuser("aucune exigence");
}

// ---- Les mesures ----
static int comparer(const void *a, const void *b)
{
    const long x = *(const long *)a, y = *(const long *)b;
    return (x > y) - (x < y);
}

static long mesurer(const cJSON *preuve)
{
    const cJSON *valeurs = champ(preuve, "valeurs"), *x;
    const int n = cJSON_GetArraySize(valeurs);
    long *v = tenu(malloc((size_t)n * sizeof *v)), somme = 0, positives = 0;
    int i = 0;
    cJSON_ArrayForEach(x, valeurs) {
        v[i] = (long)x->valuedouble;
        somme += v[i];
        positives += v[i++] > 0;
    }
    qsort(v, (size_t)n, sizeof *v, comparer);
    const char *c = chaine(preuve, "calcul");
    const long m = !strcmp(c, "somme") ? somme : !strcmp(c, "part") ? 1000 * positives / n                                     // Pour mille.
                 : v[(!strcmp(c, "min") ? 1 : !strcmp(c, "max") ? n : !strcmp(c, "p50") ? (n + 1) / 2 : (95 * n + 99) / 100) - 1];
    free(v);
    return m;
}

// L'état d'une exigence. L'ordre compte : une preuve périmée n'est pas lue. mesure vaut -1 s'il n'y en a pas.
static const char *juger(const cJSON *e, const cJSON *dossier, long *mesure, char **raison)
{
    const char *id = chaine(e, "preuve"), *etat = "périmée";
    const cJSON *p = id ? trouver(champ(dossier, "preuves"), id, NULL) : NULL;
    int n;
    *mesure = -1;
    if (!p) {
        n = asprintf(raison, "aucune preuve");
        etat = "sans preuve";
    } else {
        const long age = jour(champ(dossier, "jour")) - jour(champ(p, "jour"));
        const int combien = cJSON_GetArraySize(champ(p, "valeurs"));
        if (!egal(p, "commit", chaine(dossier, "commit")))
            n = asprintf(raison, "mesurée sur %s", chaine(p, "commit"));
        else if (age < 0)
            n = asprintf(raison, "datée du futur");
        else if (age > nombre(dossier, "validite_jours"))
            n = asprintf(raison, "mesurée il y a %ld jours", age);
        else if (egal(p, "calcul", "p95") && combien < 20) {       // Sur cinq mesures, « 95 % » est simplement la plus grande.
            n = asprintf(raison, "20 mesures au moins, %d reçues", combien);
            etat = "sans preuve";
        } else {
            const long seuil = nombre(e, "seuil");
            const bool max = egal(e, "sens", "max");
            *mesure = mesurer(p);
            n = asprintf(raison, "attendu : %ld au %s", seuil, max ? "plus" : "moins");
            etat = (max ? *mesure <= seuil : *mesure >= seuil) ? "tenue" : "manquée";
        }
    }
    if (n < 0)
        tenu(NULL);
    return etat;
}

// ---- La réponse ----
static cJSON *RESTE;

static cJSON *ligne(const char *genre, const cJSON *o, bool bon)
{
    cJSON *l = tenu(cJSON_CreateObject());
    cJSON_AddStringToObject(l, genre, chaine(o, "id"));
    if (!bon)
        cJSON_AddItemToArray(RESTE, tenu(cJSON_CreateString(chaine(o, "id"))));
    return l;
}

static void ecrire(cJSON *l)
{
    char *s = tenu(cJSON_PrintUnformatted(l));
    puts(s);
    free(s);
    cJSON_Delete(l);
}

static bool tenue(const cJSON *dossier, const char *id)
{
    return id && egal(trouver(champ(dossier, "exigences"), id, NULL), "\x01" "etat", "tenue");
}

static bool recevoir(cJSON *dossier)
{
    RESTE = tenu(cJSON_CreateArray());
    bool refus = false;
    int tenues = 0, ouvertes = 0;
    cJSON *o;
    cJSON_ArrayForEach(o, champ(dossier, "exigences")) {
        long mesure;
        char *raison;
        const char *etat = juger(o, dossier, &mesure, &raison);
        const bool bon = !strcmp(etat, "tenue");
        tenues += bon;
        refus |= !strcmp(etat, "manquée") && cJSON_IsTrue(champ(o, "bloquante"));
        cJSON *l = ligne("exigence", o, bon);
        cJSON_AddStringToObject(l, "etat", etat);
        cJSON_AddItemToObject(l, "mesure", tenu(mesure < 0 ? cJSON_CreateNull() : cJSON_CreateNumber((double)mesure)));
        cJSON_AddStringToObject(l, "raison", raison);
        cJSON_AddStringToObject(o, "\x01" "etat", etat);           // Un nom qu'aucun dossier ordinaire ne contient.
        ecrire(l);
        free(raison);
    }
    cJSON_ArrayForEach(o, champ(dossier, "menaces")) {
        const long risque = nombre(o, "vraisemblance") * nombre(o, "gravite");
        const char *etat = tenue(dossier, chaine(o, "exigence")) ? "couverte" : texte(champ(o, "acceptee_par")) && risque < GRAVE ? "acceptée" : "ouverte";
        const bool ouverte = !strcmp(etat, "ouverte");
        ouvertes += ouverte;
        refus |= ouverte && risque >= GRAVE;
        cJSON *l = ligne("menace", o, !ouverte);
        cJSON_AddNumberToObject(l, "risque", (double)risque);
        cJSON_AddStringToObject(l, "etat", etat);
        ecrire(l);
    }
    cJSON_ArrayForEach(o, champ(dossier, "decisions")) {
        const cJSON *exigences = champ(o, "exigences"), *x;
        bool bon = exigences->child;
        cJSON_ArrayForEach(x, exigences)
            bon = bon && tenue(dossier, x->valuestring);
        const char *etat = !champ(o, "ecartes")->child ? "sans alternative" : bon ? "étayée" : "à revoir";
        cJSON *l = ligne("decision", o, !strcmp(etat, "étayée"));
        cJSON_AddStringToObject(l, "etat", etat);
        ecrire(l);
    }
    const bool recevable = !refus && !RESTE->child;
    cJSON *l = tenu(cJSON_CreateObject());
    cJSON_AddStringToObject(l, "verdict", refus ? "refusé" : recevable ? "recevable" : "à compléter");
    cJSON_AddNumberToObject(l, "tenues", tenues);
    cJSON_AddNumberToObject(l, "exigences", cJSON_GetArraySize(champ(dossier, "exigences")));
    cJSON_AddNumberToObject(l, "ouvertes", ouvertes);
    cJSON_AddItemToObject(l, "reste", RESTE);
    ecrire(l);
    return recevable;
}

int main(void)
{
    char *entree = NULL;
    size_t capacite = 0;
    const ssize_t taille = getdelim(&entree, &capacite, EOF, stdin);
    // mbstowcs relit tout le texte : elle refuse le premier octet qui n'est pas de l'UTF-8.
    const bool lisible = taille > 0 && setlocale(LC_CTYPE, "C.UTF-8") && mbstowcs(NULL, entree, 0) != (size_t)-1;
    cJSON *dossier = lisible ? cJSON_ParseWithOpts(entree, NULL, true) : NULL;
    int code = 2;
    if (controler(dossier))
        code = recevoir(dossier) ? 0 : 1;
    else {
        cJSON *l = tenu(cJSON_CreateObject());
        cJSON_AddStringToObject(l, "erreur", REFUS);
        ecrire(l);
    }
    cJSON_Delete(dossier);
    free(REFUS);
    free(entree);
    return code;
}
