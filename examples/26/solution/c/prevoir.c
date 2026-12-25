/* Le service de prévision : une demande par ligne, une réponse par ligne, puis un bilan. */
#define _GNU_SOURCE
#include <cjson/cJSON.h>
#include <math.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define FENETRE 8
#define ROLES 4
#define VARIABLES 10
#define PROJECTION 5
#define SEUIL 90.0
#define HORIZON 7.0
#define PLANCHER 1e-4
#define ASSEZ 200
#define PSI_ALERTE 0.25
#define REFUS_ALERTE 0.05

static const char *const roles[ROLES] = {"base", "journaux", "sauvegardes", "fichiers"};
static const char *const noms[VARIABLES] = {"utilise", "pente_1", "pente_7", "hausse_max", "ecrit_pct", "projection",
                                            "role_base", "role_journaux", "role_sauvegardes", "role_fichiers"};

struct mesure { double jour, utilise, ecrit; };
struct demande { const char *disque; int role; double capacite; struct mesure m[FENETRE]; };

struct arbre { int taille, *variable, *gauche, *droite; double *seuil, *valeur; };
struct suivie { const char *nom; int place, cases; double *bornes, *parts; long *compte; };
struct modele {
    cJSON *source; /* Les textes du modèle y restent. */
    const char *version;
    double depart, pas, seuil;
    int arbres, suivies;
    struct arbre *arbre;
    struct suivie *suivie;
};

static void *place(size_t n, size_t taille)
{
    void *p = calloc(n ? n : 1, taille);
    if (!p)
        abort();
    return p;
}

static const cJSON *champ(const cJSON *objet, const char *cle)
{
    return cJSON_IsObject(objet) ? cJSON_GetObjectItemCaseSensitive(objet, cle) : NULL;
}

static bool nombre(const cJSON *objet, const char *cle, double *valeur)
{
    const cJSON *v = champ(objet, cle);
    *valeur = cJSON_IsNumber(v) ? v->valuedouble : NAN;
    return isfinite(*valeur);
}

/* Vérifie la demande. Renvoie NULL, ou le nom du premier défaut trouvé. */
static const char *lire(const cJSON *json, struct demande *d)
{
    if (!cJSON_IsObject(json))
        return "json";
    const char *role = cJSON_GetStringValue(champ(json, "role"));
    const cJSON *mesures = champ(json, "mesures"), *x;
    d->disque = cJSON_GetStringValue(champ(json, "disque"));
    if (!d->disque || !*d->disque || !role || !cJSON_IsArray(mesures) || !nombre(json, "capacite_gio", &d->capacite))
        return "champ";
    int n = 0;
    cJSON_ArrayForEach(x, mesures) { /* Un tableau tournant : à la fin, il ne reste que les huit derniers jours. */
        struct mesure *m = &d->m[n++ % FENETRE];
        if (!nombre(x, "jour", &m->jour) || m->jour != trunc(m->jour) || !nombre(x, "utilise_pct", &m->utilise) || !nombre(x, "ecrit_gio", &m->ecrit))
            return "champ";
    }
    for (d->role = 0; d->role < ROLES && strcmp(roles[d->role], role); d->role++)
        ;
    if (d->role == ROLES)
        return "role";
    if (n < FENETRE)
        return "historique";
    struct mesure ordre[FENETRE];
    for (int i = 0; i < FENETRE; i++)
        ordre[i] = d->m[(n + i) % FENETRE];
    memcpy(d->m, ordre, sizeof ordre);
    bool possible = d->capacite > 0, fraction = true;
    for (int i = 0; i < FENETRE; i++) {
        if (i && d->m[i].jour != d->m[i - 1].jour + 1)
            return "trou";
        possible = possible && d->m[i].utilise >= 0 && d->m[i].utilise <= 100 && d->m[i].ecrit >= 0;
        fraction = fraction && d->m[i].utilise <= 1;
    }
    return !possible ? "valeur" : fraction ? "unite" : NULL;
}

static void variables(const struct demande *d, double x[VARIABLES])
{
    double hausse = -INFINITY, ecrit = 0, dernier = d->m[FENETRE - 1].utilise;
    for (int i = 1; i < FENETRE; i++) {
        hausse = fmax(hausse, d->m[i].utilise - d->m[i - 1].utilise);
        ecrit += d->m[i].ecrit;
    }
    ecrit = ecrit / (FENETRE - 1) * 100 / d->capacite;
    x[0] = dernier;
    x[1] = dernier - d->m[FENETRE - 2].utilise;
    x[2] = (dernier - d->m[0].utilise) / (FENETRE - 1);
    x[3] = hausse;
    x[4] = ecrit;
    x[PROJECTION] = dernier + HORIZON * ecrit;
    for (int r = 0; r < ROLES; r++)
        x[PROJECTION + 1 + r] = d->role == r;
}

static double probabilite(const struct modele *m, const double x[VARIABLES])
{
    double somme = m->depart;
    for (int i = 0; i < m->arbres; i++) {
        const struct arbre *a = &m->arbre[i];
        int n = 0;
        while (a->variable[n] >= 0) /* scikit-learn compare des nombres de 32 bits. */
            n = (float)x[a->variable[n]] <= a->seuil[n] ? a->gauche[n] : a->droite[n];
        somme += m->pas * a->valeur[n];
    }
    return somme >= 0 ? 1 / (1 + exp(-somme)) : exp(somme) / (1 + exp(somme));
}

/* ---- Le modèle ---- */

static double *liste(const cJSON *objet, const char *cle, int *n)
{
    const cJSON *v = champ(objet, cle), *x;
    if (!cJSON_IsArray(v))
        return NULL;
    double *t = place(cJSON_GetArraySize(v), sizeof *t);
    *n = 0;
    cJSON_ArrayForEach(x, v) {
        if (!cJSON_IsNumber(x)) {
            free(t);
            return NULL;
        }
        t[(*n)++] = x->valuedouble;
    }
    return t;
}

static int *entiers(const cJSON *objet, const char *cle, int *n)
{
    double *t = liste(objet, cle, n);
    if (!t)
        return NULL;
    int *e = place(*n, sizeof *e);
    for (int i = 0; i < *n; i++)
        e[i] = t[i] > -1e9 && t[i] < 1e9 ? (int)t[i] : VARIABLES; /* Hors de tout tableau : sera refusé. */
    free(t);
    return e;
}

static bool arbre_lire(const cJSON *json, struct arbre *a)
{
    int g = 0, d = 0, s = 0, v = 0;
    a->variable = entiers(json, "variable", &a->taille);
    a->gauche = entiers(json, "gauche", &g);
    a->droite = entiers(json, "droite", &d);
    a->seuil = liste(json, "seuil", &s);
    a->valeur = liste(json, "valeur", &v);
    if (!a->variable || !a->gauche || !a->droite || !a->seuil || !a->valeur || !a->taille || g != a->taille || d != g || s != g || v != g)
        return false;
    for (int n = 0; n < a->taille; n++) /* Un fichier piégé ne doit ni lire hors du tableau, ni tourner sans fin. */
        if (a->variable[n] >= VARIABLES
            || (a->variable[n] >= 0 && (a->gauche[n] <= n || a->gauche[n] >= a->taille || a->droite[n] <= n || a->droite[n] >= a->taille)))
            return false;
    return true;
}

static bool suivie_lire(const cJSON *json, struct suivie *s)
{
    int b = 0;
    s->nom = json->string;
    s->bornes = liste(json, "bornes", &b);
    s->parts = liste(json, "parts", &s->cases);
    s->compte = place(s->cases, sizeof *s->compte);
    while (s->place < VARIABLES && strcmp(noms[s->place], s->nom))
        s->place++;
    return s->bornes && s->parts && s->cases == b + 1 && s->place < VARIABLES;
}

static void modele_fermer(struct modele *m)
{
    for (int i = 0; i < m->arbres; i++) {
        struct arbre *a = &m->arbre[i];
        free(a->variable), free(a->gauche), free(a->droite), free(a->seuil), free(a->valeur);
    }
    for (int i = 0; i < m->suivies; i++)
        free(m->suivie[i].bornes), free(m->suivie[i].parts), free(m->suivie[i].compte);
    free(m->arbre);
    free(m->suivie);
    cJSON_Delete(m->source);
}

static bool modele_ouvrir(const char *chemin, struct modele *m)
{
    char *texte = NULL;
    size_t place_texte = 0;
    FILE *f = fopen(chemin, "rb");
    if (!f)
        return false;
    ssize_t n = getdelim(&texte, &place_texte, '\0', f);
    fclose(f);
    m->source = n > 0 ? cJSON_Parse(texte) : NULL;
    free(texte);
    const cJSON *variables_lues = champ(m->source, "variables"), *arbres = champ(m->source, "arbres"), *reference = champ(m->source, "reference"), *x;
    double format;
    m->version = cJSON_GetStringValue(champ(m->source, "version"));
    if (!nombre(m->source, "format", &format) || format != 1 || !m->version || !nombre(m->source, "depart", &m->depart) || !nombre(m->source, "pas", &m->pas)
        || !nombre(m->source, "seuil", &m->seuil) || cJSON_GetArraySize(variables_lues) != VARIABLES || !cJSON_IsArray(arbres) || !cJSON_IsObject(reference))
        return false;
    int i = 0;
    cJSON_ArrayForEach(x, variables_lues)
        if (!cJSON_IsString(x) || strcmp(x->valuestring, noms[i++]))
            return false;
    m->arbre = place(cJSON_GetArraySize(arbres), sizeof *m->arbre);
    cJSON_ArrayForEach(x, arbres)
        if (!arbre_lire(x, &m->arbre[m->arbres++]))
            return false;
    m->suivie = place(cJSON_GetArraySize(reference), sizeof *m->suivie);
    cJSON_ArrayForEach(x, reference)
        if (!suivie_lire(x, &m->suivie[m->suivies++]))
            return false;
    return true;
}

/* ---- Le service ---- */

static void ecrire(cJSON *objet)
{
    char *texte = cJSON_PrintUnformatted(objet);
    if (!texte)
        abort();
    puts(texte);
    fflush(stdout);
    free(texte);
    cJSON_Delete(objet);
}

static double psi(const struct suivie *s, long total)
{
    double ecart = 0;
    for (int i = 0; i < s->cases; i++) {
        double a = fmax(s->parts[i], PLANCHER), r = fmax((double)s->compte[i] / total, PLANCHER);
        ecart += (r - a) * log(r / a);
    }
    return ecart;
}

static bool repondre(struct modele *m, const struct demande *d)
{
    double x[VARIABLES];
    variables(d, x);
    double p = probabilite(m, x);
    for (int i = 0; i < m->suivies; i++) {
        struct suivie *s = &m->suivie[i];
        int c = 0;
        while (c < s->cases - 1 && x[s->place] > s->bornes[c])
            c++;
        s->compte[c]++;
    }
    cJSON *r = cJSON_CreateObject();
    cJSON_AddStringToObject(r, "disque", d->disque);
    cJSON_AddNumberToObject(r, "probabilite", p);
    cJSON_AddBoolToObject(r, "alerte", p >= m->seuil);
    cJSON_AddBoolToObject(r, "regle", x[PROJECTION] >= SEUIL);
    cJSON_AddStringToObject(r, "version", m->version);
    ecrire(r);
    return p >= m->seuil;
}

static void compter(cJSON *refus, const char *code)
{
    cJSON *n = cJSON_GetObjectItemCaseSensitive(refus, code);
    if (n)
        cJSON_SetNumberValue(n, n->valuedouble + 1);
    else
        cJSON_AddNumberToObject(refus, code, 1);
}

static void servir(struct modele *m)
{
    long lues = 0, acceptees = 0, alertes = 0;
    char *ligne = NULL;
    size_t taille = 0;
    cJSON *refus = cJSON_CreateObject(), *derive = cJSON_CreateObject();
    while (getline(&ligne, &taille, stdin) > 0) {
        if (!ligne[strspn(ligne, " \t\r\n")])
            continue;
        lues++;
        struct demande d;
        cJSON *json = cJSON_ParseWithOpts(ligne, NULL, true);
        const char *defaut = lire(json, &d);
        if (defaut) {
            compter(refus, defaut);
            cJSON *r = cJSON_CreateObject();
            cJSON_AddStringToObject(r, "refus", defaut);
            cJSON_AddNumberToObject(r, "ligne", lues);
            ecrire(r);
        } else {
            acceptees++;
            alertes += repondre(m, &d);
        }
        cJSON_Delete(json);
    }
    free(ligne);
    double pire = 0;
    for (int i = 0; i < m->suivies && acceptees; i++) {
        double ecart = psi(&m->suivie[i], acceptees);
        cJSON_AddNumberToObject(derive, m->suivie[i].nom, ecart);
        pire = fmax(pire, ecart);
    }
    const char *etat = !lues ? "vide" : lues - acceptees > REFUS_ALERTE * lues ? "contrat" : acceptees < ASSEZ ? "trop_peu" : pire >= PSI_ALERTE ? "derive" : "stable";
    cJSON *tout = cJSON_CreateObject(), *b = cJSON_AddObjectToObject(tout, "bilan");
    cJSON_AddNumberToObject(b, "lues", lues);
    cJSON_AddNumberToObject(b, "acceptees", acceptees);
    cJSON_AddNumberToObject(b, "alertes", alertes);
    cJSON_AddItemToObject(b, "refus", refus);
    cJSON_AddItemToObject(b, "psi", derive);
    cJSON_AddStringToObject(b, "etat", etat);
    cJSON_AddStringToObject(b, "version", m->version);
    ecrire(tout);
}

int main(void)
{
    const char *chemin = getenv("MODELE");
    struct modele m = {0};
    int code = 0;
    if (modele_ouvrir(chemin ? chemin : "modele.json", &m)) {
        servir(&m);
    } else {
        fputs("modèle refusé : illisible, abîmé, ou prévu pour d'autres variables\n", stderr);
        code = 2;
    }
    modele_fermer(&m);
    return code;
}
