// Un veilleur : il apprend l'habitude, voit ce qui s'en écarte, regroupe les alertes, et classe les causes avec leurs preuves.
// Il ne répare rien. Il propose un geste à une personne, ou explique pourquoi il n'en propose pas.
//
// Mémoire : un service est un numéro, une alerte aussi. Les tables durent tout le programme, et sont libérées à la fin.
#include <cjson/cJSON.h>
#include <math.h>
#include <stdarg.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

enum { HEURE = 3600, SEMAINE = 7 * 86400, SERVICES = 64, CASES = 168 };

typedef struct {
    long semaine;
    double v;
} point;

typedef struct {
    int service;
    char *mesure;
    point *cases[CASES];
    int ncases[CASES];
    long suite, heure;                                             // L'heure pour laquelle le repère a été calculé.
    bool connu;                                                    // Faux : pas assez de passé.
    double centre, echelle;
} serie;

typedef struct {
    int service;
    char *nom;
    long t;                                                        // Première apparition.
} signal_vu;

typedef struct {
    long debut, fin, alertes;
    signal_vu *vus;
    int nvus;
} incident;

typedef struct {
    char *quoi;
    int service;
    long t;
} changement;

typedef struct {
    int service;
    long points;
    cJSON *pour, *contre;
} cause;

static cJSON *TOPOLOGIE;
static const char *NOMS[SERVICES];                                 // Triés, pour départager les égalités. Appartiennent à TOPOLOGIE.
static bool DIRECT[SERVICES][SERVICES], SOUS[SERVICES][SERVICES];  // Dépend de : tout de suite, ou de proche en proche.
static int NSERVICES;
static serie **SERIES;
static incident *INCIDENTS;
static changement *CHANGEMENTS;
static int NSERIES, NINCIDENTS, NCHANGEMENTS;
static long SILENCE, MAINTENANT;
static double SEUIL, PLANCHER;
static long SUITE, MINIMUM, MEMOIRE, FENETRE, RETARD, MARGE, CAUSES;

static void mourir(const char *texte)
{
    fprintf(stderr, "%s\n", texte);
    exit(2);
}

static void *tenu(void *p)
{
    if (!p)
        mourir("mémoire épuisée");
    return p;
}

static void *agrandir(void *p, int n, size_t taille) { return tenu(realloc(p, (size_t)(n + 1) * taille)); }
static char *copie(const char *s) { return tenu(strdup(s)); }
static const cJSON *champ(const cJSON *o, const char *nom) { return cJSON_GetObjectItemCaseSensitive(o, nom); }
static const char *texte(const cJSON *o, const char *nom) { return cJSON_GetStringValue(champ(o, nom)); }
static double nombre(const cJSON *o, const char *nom) { const cJSON *v = champ(o, nom); return cJSON_IsNumber(v) ? v->valuedouble : 0; }
static double arrondi(double x) { return floor(x * 10 + 0.5) / 10; }   // Le même dans tous les langages.
static int par_nom(const void *a, const void *b) { return strcmp(*(const char *const *)a, *(const char *const *)b); }
static int par_valeur(const void *a, const void *b) { double x = *(const double *)a, y = *(const double *)b; return (x > y) - (x < y); }

static int trouver(const char *nom)
{
    for (int i = 0; nom && i < NSERVICES; i++)
        if (!strcmp(NOMS[i], nom))
            return i;
    return -1;
}

__attribute__((format(printf, 2, 3))) static void dire(cJSON *liste, const char *format, ...)
{
    char *t;
    va_list a;
    va_start(a, format);
    if (vasprintf(&t, format, a) < 0)
        mourir("mémoire épuisée");
    va_end(a);
    cJSON_AddItemToArray(liste, tenu(cJSON_CreateString(t)));
    free(t);
}

// ---- Détecter : comparer à la même heure de la même journée, les semaines d'avant ----
static double mediane(double *v, int n)
{
    qsort(v, (size_t)n, sizeof *v, par_valeur);
    return n % 2 ? v[n / 2] : (v[n / 2 - 1] + v[n / 2]) / 2;
}

// La médiane, et l'écart habituel autour d'elle. Une journée folle ne les déplace presque pas.
static void reperer(serie *s, int numero, long semaine)
{
    double *passe = tenu(malloc((size_t)(s->ncases[numero] + 1) * sizeof *passe));
    int n = 0;
    for (int i = 0; i < s->ncases[numero]; i++) {
        point p = s->cases[numero][i];
        if (p.semaine >= semaine - MEMOIRE && p.semaine < semaine)
            passe[n++] = p.v;
    }
    s->connu = n > 0 && n >= MINIMUM;
    if (s->connu) {
        s->centre = mediane(passe, n);
        for (int i = 0; i < n; i++)
            passe[i] = fabs(passe[i] - s->centre);
        s->echelle = fmax(fmax(1.4826 * mediane(passe, n), PLANCHER * fabs(s->centre)), 0.001);
    }
    free(passe);
}

static serie *trouver_serie(int service, const char *mesure)
{
    for (int i = 0; i < NSERIES; i++)
        if (SERIES[i]->service == service && !strcmp(SERIES[i]->mesure, mesure))
            return SERIES[i];
    SERIES = agrandir(SERIES, NSERIES, sizeof *SERIES);
    serie *s = SERIES[NSERIES++] = tenu(calloc(1, sizeof *s));
    s->service = service;
    s->mesure = copie(mesure);
    s->heure = -1;
    return s;
}

static void alerter(int service, const char *nom, long t);

static cJSON *mesurer(int service, const char *mesure, long t, double v)
{
    serie *s = trouver_serie(service, mesure);
    long heure = t / HEURE, semaine = t / SEMAINE;
    int numero = (int)(heure % CASES);
    if (s->heure != heure) {
        s->heure = heure;
        reperer(s, numero, semaine);
    }
    s->cases[numero] = agrandir(s->cases[numero], s->ncases[numero], sizeof(point));
    s->cases[numero][s->ncases[numero]++] = (point){semaine, v};
    if (!s->connu)                                                 // Pas assez de passé : on se tait, plutôt que d'inventer.
        return NULL;
    double ecart = (v - s->centre) / s->echelle;
    s->suite = fabs(ecart) >= SEUIL ? s->suite + 1 : 0;
    if (s->suite < SUITE)
        return NULL;
    alerter(service, mesure, t);
    if (s->suite > SUITE)                                          // Déjà dit.
        return NULL;
    cJSON *r = tenu(cJSON_CreateObject());
    cJSON_AddStringToObject(r, "alerte", mesure);
    cJSON_AddStringToObject(r, "service", NOMS[service]);
    cJSON_AddNumberToObject(r, "t", (double)t);
    cJSON_AddNumberToObject(r, "v", v);
    cJSON_AddNumberToObject(r, "attendu", arrondi(s->centre));
    cJSON_AddNumberToObject(r, "ecart", arrondi(ecart));
    return r;
}

// ---- Regrouper ----
static bool en_maintenance(int service, long t)
{
    const cJSON *m, *s;
    cJSON_ArrayForEach(m, champ(TOPOLOGIE, "maintenances")) {
        long depuis = ((t - (long)nombre(m, "debut")) % SEMAINE + SEMAINE) % SEMAINE;   // En C, -1 % 7 vaut -1.
        if (depuis >= (long)nombre(m, "duree"))
            continue;
        cJSON_ArrayForEach(s, champ(m, "services"))
            if (trouver(cJSON_GetStringValue(s)) == service)
                return true;
    }
    return false;
}

// L'un dépend de l'autre, ou les deux s'appuient directement sur le même service.
static bool lies(int a, int b)
{
    bool commun = a == b || SOUS[a][b] || SOUS[b][a];
    for (int s = 0; s < NSERVICES && !commun; s++)
        commun = DIRECT[a][s] && DIRECT[b][s];
    return commun;
}

static bool proche(const incident *i, int service, long t)
{
    for (int k = 0; k < i->nvus && t - i->fin <= FENETRE; k++)
        if (lies(service, i->vus[k].service))
            return true;
    return false;
}

static void retenir(incident *i, int service, const char *nom, long t)
{
    for (int k = 0; k < i->nvus; k++)
        if (i->vus[k].service == service && !strcmp(i->vus[k].nom, nom)) {
            if (t < i->vus[k].t)
                i->vus[k].t = t;
            return;
        }
    i->vus = agrandir(i->vus, i->nvus, sizeof *i->vus);
    i->vus[i->nvus++] = (signal_vu){service, copie(nom), t};
}

static void liberer_incident(incident *i)
{
    for (int k = 0; k < i->nvus; k++)
        free(i->vus[k].nom);
    free(i->vus);
}

static void alerter(int service, const char *nom, long t)
{
    if (en_maintenance(service, t)) {
        SILENCE++;
        return;
    }
    int premier = -1, gardes = 0;
    for (int n = 0; n < NINCIDENTS; n++) {
        incident x = INCIDENTS[n];
        if (proche(&x, service, t)) {
            if (premier >= 0) {                                    // Cette alerte fait le pont : c'était le même incident.
                INCIDENTS[premier].alertes += x.alertes;
                for (int k = 0; k < x.nvus; k++)
                    retenir(&INCIDENTS[premier], x.vus[k].service, x.vus[k].nom, x.vus[k].t);
                liberer_incident(&x);
                continue;
            }
            premier = gardes;
        }
        INCIDENTS[gardes++] = x;
    }
    NINCIDENTS = gardes;
    if (premier < 0) {
        INCIDENTS = agrandir(INCIDENTS, NINCIDENTS, sizeof *INCIDENTS);
        premier = NINCIDENTS++;
        INCIDENTS[premier] = (incident){.debut = t};
    }
    INCIDENTS[premier].fin = t;
    INCIDENTS[premier].alertes++;
    retenir(&INCIDENTS[premier], service, nom, t);
}

// ---- Chercher la cause : des points, et surtout des raisons ----
// Les alertes d'un service, triées et séparées par des virgules. NULL s'il est resté muet.
static char *sonneries(const incident *i, int service, long *premiere)
{
    const char **noms = tenu(malloc((size_t)(i->nvus + 1) * sizeof *noms));
    int n = 0;
    size_t taille = 1;
    for (int k = 0; k < i->nvus; k++) {
        if (i->vus[k].service != service)
            continue;
        if (!n || i->vus[k].t < *premiere)
            *premiere = i->vus[k].t;
        taille += strlen(i->vus[k].nom) + 2;
        noms[n++] = i->vus[k].nom;
    }
    qsort(noms, (size_t)n, sizeof *noms, par_nom);
    char *r = n ? tenu(calloc(taille, 1)) : NULL;
    for (int k = 0; k < n; k++) {
        if (k)
            strcat(r, ", ");
        strcat(r, noms[k]);
    }
    free(noms);
    return r;
}

static int chercher_causes(const incident *i, cause *r)
{
    bool touche[SERVICES] = {0};
    int total = 0, n = 0;
    for (int k = 0; k < i->nvus; k++)
        touche[i->vus[k].service] = true;
    for (int s = 0; s < NSERVICES; s++)
        total += touche[s];
    for (int c = 0; c < NSERVICES; c++) {
        int explique = 0;
        for (int s = 0; s < NSERVICES; s++)
            explique += touche[s] && (s == c || SOUS[s][c]);
        if (!explique)                                             // Aucun service touché n'en dépend : hors de cause.
            continue;
        cause x = {c, explique * 100 / total, tenu(cJSON_CreateArray()), tenu(cJSON_CreateArray())};
        dire(x.pour, "explique %d services sur %d", explique, total);
        long premiere = 0;
        char *noms = sonneries(i, c, &premiere);
        if (noms) {
            dire(x.pour, "en alerte : %s", noms);
            x.points += 30;
            if (premiere - i->debut > RETARD) {
                dire(x.contre, "en alerte %ld s après le début", premiere - i->debut);
                x.points -= 20;
            }
            free(noms);
        } else {
            dire(x.contre, "aucune alerte sur ce service");
        }
        for (int k = NCHANGEMENTS - 1; k >= 0; k--) {
            const changement *h = &CHANGEMENTS[k];
            if (h->service != c || h->t < i->debut - HEURE || h->t > i->fin)
                continue;
            if (h->t <= i->debut) {
                dire(x.pour, "changement %ld s avant : %s", i->debut - h->t, h->quoi);
                x.points += 40;
            } else {
                dire(x.contre, "changement %ld s après : %s", h->t - i->debut, h->quoi);
            }
            break;
        }
        int place = n++;                                           // Tri par insertion : à égalité, l'ordre alphabétique demeure.
        for (; place > 0 && r[place - 1].points < x.points; place--)
            r[place] = r[place - 1];
        r[place] = x;
    }
    return n;
}

static bool sonne(const incident *i, int service, const char *nom)
{
    for (int k = 0; nom && k < i->nvus; k++)
        if (i->vus[k].service == service && !strcmp(i->vus[k].nom, nom))
            return true;
    return false;
}

static void raison(cJSON *action, const char *debut, const char *a, const char *b)
{
    char *t;
    if (asprintf(&t, "%s%s%s%s", debut, a, b ? ", " : "", b ? b : "") < 0)
        mourir("mémoire épuisée");
    cJSON_AddStringToObject(action, "raison", t);
    free(t);
}

// Un geste écrit d'avance, pour une cause qui se détache. Sinon, la raison de ne rien proposer.
static cJSON *proposer(const incident *i, const cause *c, int n)
{
    cJSON *r = tenu(cJSON_CreateObject());
    const char *premiere = NOMS[c[0].service];
    if (n > 1 && c[0].points - c[1].points < MARGE) {
        raison(r, "causes trop proches : ", premiere, NOMS[c[1].service]);
        return r;
    }
    const cJSON *b;
    cJSON_ArrayForEach(b, champ(TOPOLOGIE, "runbooks")) {
        if (trouver(texte(b, "service")) != c[0].service || !sonne(i, c[0].service, texte(b, "alerte")))
            continue;
        cJSON_AddItemToObject(r, "outil", cJSON_Duplicate(champ(b, "outil"), true));
        cJSON_AddStringToObject(r, "cible", premiere);
        cJSON_AddItemToObject(r, "runbook", cJSON_Duplicate(champ(b, "nom"), true));
        return r;
    }
    raison(r, "aucun runbook pour ", premiere, NULL);
    return r;
}

static cJSON *bilan(void)
{
    cJSON *r = tenu(cJSON_CreateObject()), *liste = cJSON_AddArrayToObject(r, "incidents");
    for (int n = 0; n < NINCIDENTS; n++) {
        const incident *i = &INCIDENTS[n];
        cause c[SERVICES];
        int nc = chercher_causes(i, c);
        cJSON *x = tenu(cJSON_CreateObject());
        cJSON_AddItemToArray(liste, x);
        cJSON_AddNumberToObject(x, "incident", n + 1);
        cJSON_AddNumberToObject(x, "debut", (double)i->debut);
        cJSON_AddNumberToObject(x, "fin", (double)i->fin);
        cJSON_AddBoolToObject(x, "ouvert", MAINTENANT - i->fin <= FENETRE);
        cJSON_AddNumberToObject(x, "alertes", (double)i->alertes);
        cJSON *noms = cJSON_AddArrayToObject(x, "services"), *causes = cJSON_AddArrayToObject(x, "causes");
        for (int s = 0; s < NSERVICES; s++)
            for (int k = 0; k < i->nvus; k++)
                if (i->vus[k].service == s) {
                    cJSON_AddItemToArray(noms, cJSON_CreateString(NOMS[s]));
                    break;
                }
        cJSON_AddItemToObject(x, "action", proposer(i, c, nc));
        for (int k = 0; k < nc; k++) {
            if (k >= CAUSES) {
                cJSON_Delete(c[k].pour);
                cJSON_Delete(c[k].contre);
                continue;
            }
            cJSON *o = tenu(cJSON_CreateObject());
            cJSON_AddStringToObject(o, "service", NOMS[c[k].service]);
            cJSON_AddNumberToObject(o, "points", (double)c[k].points);
            cJSON_AddItemToObject(o, "pour", c[k].pour);
            cJSON_AddItemToObject(o, "contre", c[k].contre);
            cJSON_AddItemToArray(causes, o);
        }
    }
    cJSON_AddNumberToObject(r, "silence", (double)SILENCE);
    return r;
}

// ---- Les événements : une réponse, ou NULL. `erreur` dit pourquoi l'événement a été refusé ----
static cJSON *traiter(const cJSON *o, const char **erreur)
{
    static const char *const GENRES[] = {"mesure", "alerte", "changement", "bilan"};
    static const char *const INVALIDES[] = {"champ invalide : mesure", "champ invalide : alerte", "champ invalide : changement"};
    int g = 0;
    while (g < 4 && !(cJSON_IsObject(o) && champ(o, GENRES[g])))
        g++;
    if (g == 4)
        return *erreur = "genre inconnu", NULL;
    if (g == 3)
        return bilan();
    const char *nom = texte(o, GENRES[g]);
    if (!nom || !*nom)
        return *erreur = INVALIDES[g], NULL;
    int service = trouver(texte(o, "service"));
    if (service < 0)
        return *erreur = "service inconnu", NULL;
    double t = nombre(o, "t"), v = nombre(o, "v");
    if (!cJSON_IsNumber(champ(o, "t")) || t < 0 || t > 9007199254740992.0 || t != floor(t))
        return *erreur = "champ invalide : t", NULL;
    if (g == 0 && !cJSON_IsNumber(champ(o, "v")))
        return *erreur = "champ invalide : v", NULL;
    if ((long)t < MAINTENANT)
        return *erreur = "temps en arrière", NULL;
    MAINTENANT = (long)t;
    if (g == 0)
        return mesurer(service, nom, MAINTENANT, v);
    if (g == 1) {
        alerter(service, nom, MAINTENANT);
    } else {
        CHANGEMENTS = agrandir(CHANGEMENTS, NCHANGEMENTS, sizeof *CHANGEMENTS);
        CHANGEMENTS[NCHANGEMENTS++] = (changement){copie(nom), service, MAINTENANT};
    }
    return NULL;
}

static void charger(void)
{
    const char *chemin = getenv("TOPOLOGIE");
    FILE *f = chemin ? fopen(chemin, "rb") : NULL;
    char *brut = NULL;
    size_t place = 0;
    if (!f || getdelim(&brut, &place, '\0', f) < 0 || !(TOPOLOGIE = cJSON_Parse(brut)))
        mourir("TOPOLOGIE : fichier illisible");
    fclose(f);
    free(brut);
    const cJSON *s, *d, *r = champ(TOPOLOGIE, "reglages");
    cJSON_ArrayForEach(s, champ(TOPOLOGIE, "services")) {
        if (NSERVICES == SERVICES)
            mourir("TOPOLOGIE : trop de services");
        NOMS[NSERVICES++] = s->string;
    }
    qsort(NOMS, (size_t)NSERVICES, sizeof *NOMS, par_nom);
    cJSON_ArrayForEach(s, champ(TOPOLOGIE, "services"))
        cJSON_ArrayForEach(d, s) {
            int de = trouver(s->string), vers = trouver(cJSON_GetStringValue(d));
            if (vers < 0)
                mourir("TOPOLOGIE : dépendance inconnue");
            DIRECT[de][vers] = SOUS[de][vers] = true;
        }
    for (int k = 0; k < NSERVICES; k++)                            // Warshall : si a dépend de k, et k de b, alors a dépend de b.
        for (int a = 0; a < NSERVICES; a++)
            for (int b = 0; b < NSERVICES; b++)
                SOUS[a][b] |= SOUS[a][k] && SOUS[k][b];
    SEUIL = nombre(r, "seuil"), PLANCHER = nombre(r, "plancher");
    SUITE = (long)nombre(r, "suite"), MINIMUM = (long)nombre(r, "minimum"), MEMOIRE = (long)nombre(r, "memoire"), FENETRE = (long)nombre(r, "fenetre");
    RETARD = (long)nombre(r, "retard"), MARGE = (long)nombre(r, "marge"), CAUSES = (long)nombre(r, "causes");
}

static void liberer(void)
{
    for (int i = 0; i < NSERIES; i++) {
        for (int c = 0; c < CASES; c++)
            free(SERIES[i]->cases[c]);
        free(SERIES[i]->mesure);
        free(SERIES[i]);
    }
    for (int i = 0; i < NINCIDENTS; i++)
        liberer_incident(&INCIDENTS[i]);
    for (int i = 0; i < NCHANGEMENTS; i++)
        free(CHANGEMENTS[i].quoi);
    free(SERIES);
    free(INCIDENTS);
    free(CHANGEMENTS);
    cJSON_Delete(TOPOLOGIE);
}

int main(void)
{
    charger();
    char *ligne = NULL;
    size_t place = 0;
    for (int n = 1; getline(&ligne, &place, stdin) >= 0; n++) {
        if (ligne[strspn(ligne, " \t\r\n")] == '\0')
            continue;
        const char *fin = NULL, *erreur = NULL;
        cJSON *o = cJSON_ParseWithOpts(ligne, &fin, false), *r = NULL;
        if (!o || fin[strspn(fin, " \t\r\n")])
            erreur = "illisible";
        else
            r = traiter(o, &erreur);
        if (erreur) {
            char t[128];
            snprintf(t, sizeof t, "ligne %d : %s", n, erreur);
            r = tenu(cJSON_CreateObject());
            cJSON_AddStringToObject(r, "erreur", t);
        }
        if (r) {
            char *t = tenu(cJSON_PrintUnformatted(r));
            puts(t);
            fflush(stdout);
            free(t);
        }
        cJSON_Delete(r);
        cJSON_Delete(o);
    }
    free(ligne);
    liberer();
    return 0;
}
