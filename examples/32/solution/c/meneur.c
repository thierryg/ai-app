// Le meneur d'une conversation vocale : à qui le tour, quelle phrase dire, quand se taire, et combien de temps a passé.
// Il ne contient ni oreille, ni modèle, ni voix. Il lit ce qui arrive, une ligne JSON par événement, et donne des ordres.
//
// Mémoire : un tour possède ses mots et ses phrases. liberer_tour rend tout d'un coup, que le tour soit fini ou coupé.
#include <cjson/cJSON.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

typedef struct {
    char **v;
    int n;
} liste;

// Une question, et sa réponse. Il n'y en a jamais deux à la fois.
typedef struct {
    bool ouvert, lu, complet;
    long numero, fin_parole, t_fin, t_texte, t_dire;               // -1 : pas encore.
    char *reste;
    liste mots, phrases;                                           // Ce qui n'est pas encore une phrase ; les phrases données à la voix.
    int finies, joue;                                              // joue : le numéro de la phrase en cours, 0 si la voix se tait.
    long t_joue, duree;
} tour_t;

static struct {
    double seuil, seuil_coupure, silence_max;
    long trame, debut, coupure, silence, parole_min;
    int mots_min, premiere_max, phrase_max, memoire;
    const cJSON *inventions, *abreviations;
    const char *secours;
} R;

static tour_t TOUR;
static cJSON *MESSAGES, *ORDRES;                                   // Les ordres de la ligne en cours.
static long *ATTENDUS;
static int NATTENDUS;
static long MAINTENANT, VOIX, SILENCE, DEBUT, FIN, NUMERO, INTERROMPUS, IGNORES;
static bool PAROLE;
static char REFUS[80];                                             // Vide : la ligne est bonne.

static const char BLANCS[] = " \t\r\n";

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

static void refuser(const char *raison, const char *champ) { snprintf(REFUS, sizeof REFUS, "%s%s", raison, champ); }
static const cJSON *champ(const cJSON *o, const char *nom) { return cJSON_GetObjectItemCaseSensitive(o, nom); }

static void ajouter(liste *l, char *mot)
{
    l->v = tenu(realloc(l->v, (size_t)(l->n + 1) * sizeof *l->v));
    l->v[l->n++] = mot;
}

// Oublie les n premiers.
static void retirer(liste *l, int n)
{
    for (int i = 0; i < n; i++)
        free(l->v[i]);
    l->n -= n;
    if (l->n)
        memmove(l->v, l->v + n, (size_t)l->n * sizeof *l->v);
}

static void vider(liste *l)
{
    retirer(l, l->n);
    free(l->v);
    *l = (liste){0};
}

static liste decouper(const char *texte)
{
    liste l = {0};
    for (texte += strspn(texte, BLANCS); *texte; texte += strspn(texte, BLANCS)) {
        const size_t n = strcspn(texte, BLANCS);
        ajouter(&l, tenu(strndup(texte, n)));
        texte += n;
    }
    return l;
}

static char *joindre(const liste *l, int n)
{
    char *s;
    size_t taille;
    FILE *f = tenu(open_memstream(&s, &taille));
    for (int i = 0; i < n; i++)
        fprintf(f, "%s%s", i ? " " : "", l->v[i]);
    fclose(f);
    return s;
}

static void liberer_tour(void)
{
    vider(&TOUR.mots);
    vider(&TOUR.phrases);
    free(TOUR.reste);
    TOUR = (tour_t){0};
}

static cJSON *ordonner(const char *nom, long t)
{
    cJSON *o = tenu(cJSON_CreateObject());
    cJSON_AddStringToObject(o, "ordre", nom);
    cJSON_AddNumberToObject(o, "t", (double)t);
    cJSON_AddItemToArray(ORDRES, o);
    return o;
}

static void nombre(cJSON *o, const char *nom, long v) { cJSON_AddNumberToObject(o, nom, (double)v); }

// ---- La mémoire : ce qui a été dit et entendu, pas ce qui a été écrit ----
static const char *role_de(const cJSON *m) { return cJSON_GetStringValue(champ(m, "role")); }

static void retenir(const char *role, const char *texte)
{
    if (!*texte)
        return;
    cJSON *dernier = cJSON_GetArrayItem(MESSAGES, cJSON_GetArraySize(MESSAGES) - 1);
    if (dernier && !strcmp(role_de(dernier), role)) {
        char *tout;
        if (asprintf(&tout, "%s %s", cJSON_GetStringValue(champ(dernier, "texte")), texte) < 0)
            mourir("mémoire épuisée");
        cJSON_ReplaceItemInObjectCaseSensitive(dernier, "texte", tenu(cJSON_CreateString(tout)));
        free(tout);
    } else {
        cJSON *m = tenu(cJSON_CreateObject());
        cJSON_AddStringToObject(m, "role", role);
        cJSON_AddStringToObject(m, "texte", texte);
        cJSON_AddItemToArray(MESSAGES, m);
    }
    while (cJSON_GetArraySize(MESSAGES) > R.memoire || (MESSAGES->child && strcmp(role_de(MESSAGES->child), "user")))
        cJSON_DeleteItemFromArray(MESSAGES, 0);
}

// ---- À qui le tour ? ----
static void ignorer(long t, const char *raison)
{
    IGNORES++;
    cJSON_AddStringToObject(ordonner("ignorer", t), "raison", raison);
}

static void interrompre(long t)
{
    if (!TOUR.ouvert)
        return;
    INTERROMPUS++;
    char *finies = joindre(&TOUR.phrases, TOUR.finies), *entendu = finies;
    if (TOUR.joue) {                                               // La phrase coupée : autant de mots que de temps écoulé.
        liste m = decouper(TOUR.phrases.v[TOUR.joue - 1]);
        const long n = m.n * (t - TOUR.t_joue) / TOUR.duree;
        char *partie = joindre(&m, n < m.n ? (int)n : m.n);
        if (asprintf(&entendu, "%s%s%s", finies, *finies && *partie ? " " : "", partie) < 0)
            mourir("mémoire épuisée");
        free(partie);
        free(finies);
        vider(&m);
    }
    retenir("assistant", entendu);
    cJSON *o = ordonner("taire", t);
    nombre(o, "tour", TOUR.numero);
    cJSON_AddStringToObject(o, "entendu", entendu);
    free(entendu);
    liberer_tour();
}

static void finir_parole(long t)
{
    PAROLE = false;
    if (FIN - DEBUT < R.parole_min) {
        ignorer(t, "trop court");
        return;
    }
    TOUR = (tour_t){.ouvert = true, .numero = ++NUMERO, .fin_parole = FIN, .t_fin = t, .t_texte = -1, .t_dire = -1, .reste = tenu(strdup(""))};
    ATTENDUS = tenu(realloc(ATTENDUS, (size_t)(NATTENDUS + 1) * sizeof *ATTENDUS));
    ATTENDUS[NATTENDUS++] = NUMERO;
    cJSON *o = ordonner("transcrire", t);
    nombre(o, "tour", NUMERO);
    nombre(o, "debut", DEBUT);
    nombre(o, "fin", FIN);
}

static void son(long t, double probabilite)
{
    const bool parle = probabilite >= (TOUR.joue && !PAROLE ? R.seuil_coupure : R.seuil);    // Il s'entend lui-même : on exige plus.
    if (PAROLE && parle) {
        SILENCE = 0;
        FIN = t + R.trame;
    } else if (PAROLE) {
        SILENCE += R.trame;
        if (SILENCE >= R.silence)
            finir_parole(t);
    } else if (!parle) {
        VOIX = 0;
    } else {
        if (!VOIX)
            DEBUT = t;
        VOIX += R.trame;
        if (VOIX < (TOUR.ouvert ? R.coupure : R.debut))            // Une toux ne coupe pas une réponse.
            return;
        PAROLE = true;
        VOIX = SILENCE = 0;
        FIN = t + R.trame;
        interrompre(t);
        nombre(ordonner("ecouter", t), "debut", DEBUT);
    }
}

static bool attendu(long n)
{
    for (int i = 0; i < NATTENDUS; i++)
        if (ATTENDUS[i] == n) {
            ATTENDUS[i] = ATTENDUS[--NATTENDUS];
            return true;
        }
    return false;
}

static const char *raison_d_ecarter(const char *texte, double silence)
{
    if (!*texte)
        return "vide";
    if (silence > R.silence_max)
        return "silence";
    char *bas = tenu(strdup(texte));
    for (char *c = bas; *c; c++)
        if (*c >= 'A' && *c <= 'Z')
            *c += 'a' - 'A';
    const cJSON *i;
    bool invente = false;
    cJSON_ArrayForEach(i, R.inventions)
        invente |= strstr(bas, i->valuestring) != NULL;
    free(bas);
    return invente ? "invention" : NULL;
}

static void recevoir_texte(long t, long n, const char *brut, double silence)
{
    if (!attendu(n))
        return;
    const bool actuel = TOUR.ouvert && TOUR.numero == n;
    liste m = decouper(brut);
    char *texte = joindre(&m, m.n);
    vider(&m);
    const char *raison = raison_d_ecarter(texte, silence);
    if (raison) {
        if (actuel)
            liberer_tour();
        ignorer(t, raison);
    } else {
        retenir("user", texte);
        if (actuel) {                                              // Sinon, la personne a repris la parole : son début de phrase compte encore.
            TOUR.t_texte = t;
            cJSON *o = ordonner("demander", t);
            nombre(o, "tour", n);
            cJSON_AddItemToObject(o, "messages", tenu(cJSON_Duplicate(MESSAGES, true)));
        }
    }
    free(texte);
}

// ---- Du texte qui coule aux phrases à dire ----
static void dire(long t, int n)
{
    char *phrase = joindre(&TOUR.mots, n);
    retirer(&TOUR.mots, n);
    ajouter(&TOUR.phrases, phrase);
    if (TOUR.t_dire < 0)
        TOUR.t_dire = t;
    cJSON *o = ordonner("dire", t);
    nombre(o, "tour", TOUR.numero);
    nombre(o, "phrase", TOUR.phrases.n);
    cJSON_AddStringToObject(o, "texte", phrase);
}

// Le signe qui termine le mot, ou NULL.
static const char *signe_final(const char *mot, const char *const *signes)
{
    const size_t n = strlen(mot);
    for (; *signes; signes++) {
        const size_t s = strlen(*signes);
        if (n >= s && !strcmp(mot + n - s, *signes))
            return mot + n - s;
    }
    return NULL;
}

static bool abreviation(const char *mot)
{
    const cJSON *a;
    cJSON_ArrayForEach(a, R.abreviations)
        if (!strcmp(a->valuestring, mot))
            return true;
    return false;
}

static void recevoir_mot(long t, const char *brut)
{
    static const char *const FINS[] = {".", "!", "?", "…", NULL}, *const PAUSES[] = {",", ";", ":", NULL};
    char *mot = tenu(strdup(brut)), *fin = mot;
    for (const char *c = brut; *c; c++)
        if (!strchr("*#`", *c))
            *fin++ = *c;
    *fin = '\0';
    if (!*mot || !strcmp(mot, "-")) {
        free(mot);
        return;
    }
    ajouter(&TOUR.mots, mot);
    const int n = TOUR.mots.n;
    const char *signe = signe_final(mot, FINS);
    const bool numero = n == 1 && signe > mot && mot + strspn(mot, "0123456789") == signe;    // « 1. » ouvre une liste.
    if (signe && !numero && n >= R.mots_min && !abreviation(mot)) {
        dire(t, n);
        return;
    }
    if (n < (TOUR.phrases.n ? R.phrase_max : R.premiere_max))
        return;
    int coupe = n;
    while (coupe >= 1 && coupe >= R.mots_min && !signe_final(TOUR.mots.v[coupe - 1], PAUSES))
        coupe--;
    dire(t, coupe >= 1 && coupe >= R.mots_min ? coupe : n);
}

static void jeton(long t, const char *texte)
{
    char *tout;
    if (asprintf(&tout, "%s%s", TOUR.reste, texte) < 0)
        mourir("mémoire épuisée");
    char *mot = tout;
    for (size_t n; mot[n = strcspn(mot, BLANCS)]; mot += n + 1) {
        mot[n] = '\0';
        recevoir_mot(t, mot);
    }
    free(TOUR.reste);
    TOUR.reste = tenu(strdup(mot));
    free(tout);
}

static void secourir(long t)
{
    *TOUR.reste = '\0';
    vider(&TOUR.mots);
    TOUR.mots = decouper(R.secours);
    dire(t, TOUR.mots.n);
}

static void clore(long t)
{
    if (!TOUR.complet || TOUR.finies < TOUR.phrases.n)
        return;
    char *tout = joindre(&TOUR.phrases, TOUR.phrases.n);
    retenir("assistant", tout);
    free(tout);
    nombre(ordonner("fini", t), "tour", TOUR.numero);
    liberer_tour();
}

static void fin_reponse(long t)
{
    recevoir_mot(t, TOUR.reste);
    *TOUR.reste = '\0';
    if (TOUR.mots.n)
        dire(t, TOUR.mots.n);
    if (!TOUR.phrases.n)
        secourir(t);
    TOUR.complet = true;
    clore(t);
}

static void panne(long t)
{
    attendu(TOUR.numero);                                          // Le texte peut encore arriver : on ne l'attend plus.
    if (TOUR.t_texte < 0)
        TOUR.t_texte = t;
    TOUR.complet = true;
    secourir(t);
}

// ---- La voix : ce qui est vraiment sorti du haut-parleur ----
static void lecture(long t, long phrase, bool debut, long duree)
{
    if (debut ? TOUR.joue || phrase != TOUR.finies + 1 || phrase > TOUR.phrases.n : !TOUR.joue || TOUR.joue != phrase) {
        refuser("lecture inattendue", "");
        return;
    }
    if (!debut) {
        TOUR.joue = 0;
        TOUR.finies++;
        clore(t);
        return;
    }
    TOUR.joue = (int)phrase;
    TOUR.t_joue = t;
    TOUR.duree = duree;
    if (TOUR.lu)
        return;
    TOUR.lu = true;
    cJSON *o = ordonner("latence", t);
    nombre(o, "tour", TOUR.numero);
    nombre(o, "attente", TOUR.t_fin - TOUR.fin_parole);
    nombre(o, "transcription", TOUR.t_texte - TOUR.t_fin);
    nombre(o, "modele", TOUR.t_dire - TOUR.t_texte);
    nombre(o, "voix", t - TOUR.t_dire);
    nombre(o, "total", t - TOUR.fin_parole);
}

// ---- Les événements : chaque lecture garde le premier refus ----
static double valeur(const cJSON *o, const char *nom, double minimum, double maximum, bool entier)
{
    const cJSON *v = champ(o, nom);
    if (cJSON_IsNumber(v) && v->valuedouble >= minimum && v->valuedouble <= maximum && (!entier || v->valuedouble == (double)(long)v->valuedouble))
        return v->valuedouble;
    if (!*REFUS)
        refuser("champ invalide : ", nom);
    return minimum;
}
static long entier(const cJSON *o, const char *nom, long minimum) { return (long)valeur(o, nom, (double)minimum, 0x1p53, true); }
static double part(const cJSON *o, const char *nom) { return valeur(o, nom, 0, 1, false); }

static const char *texte(const cJSON *o, const char *nom)
{
    const char *s = cJSON_GetStringValue(champ(o, nom));
    if (!s && !*REFUS)
        refuser("champ invalide : ", nom);
    return s ? s : "";
}

static void recevoir(const cJSON *o)
{
    static const char *const GENRES[] = {"son", "texte", "jeton", "fin", "panne", "lecture"};
    enum { SON, TEXTE, JETON, FIN_REPONSE, PANNE, LECTURE, INCONNU } genre = SON;
    const char *nom = cJSON_GetStringValue(champ(o, "type"));
    while (genre < INCONNU && (!nom || strcmp(nom, GENRES[genre])))
        genre++;
    if (genre == INCONNU) {
        refuser("type inconnu", "");
        return;
    }
    const long t = entier(o, "t", 0);
    const double voix = genre == SON ? part(o, "voix") : 0;
    const long n = genre == SON ? 0 : entier(o, "tour", 1);
    const char *mots = genre == TEXTE || genre == JETON ? texte(o, "texte") : "";
    const double silence = genre == TEXTE ? part(o, "silence") : 0;
    const long phrase = genre == LECTURE ? entier(o, "phrase", 1) : 0;
    const char *etat = genre == LECTURE ? texte(o, "etat") : "fin";
    const bool debut = !strcmp(etat, "debut");
    if (!debut && strcmp(etat, "fin") && !*REFUS)
        refuser("champ invalide : ", "etat");
    const long duree = debut ? entier(o, "duree", 1) : 0;
    if (*REFUS)
        return;
    if (t < MAINTENANT) {
        refuser("temps en arrière", "");
        return;
    }
    MAINTENANT = t;
    if (genre == SON) {
        son(t, voix);
        return;
    }
    if (genre == TEXTE) {
        recevoir_texte(t, n, mots, silence);
        return;
    }
    if (!TOUR.ouvert || TOUR.numero != n)                          // Un tour déjà coupé : ses restes n'intéressent plus personne.
        return;
    if (TOUR.t_texte < 0 && genre != PANNE)
        refuser("réponse avant la question", "");
    else if (TOUR.complet && genre != LECTURE)
        refuser("réponse déjà complète", "");
    else if (genre == JETON)
        jeton(t, mots);
    else if (genre == FIN_REPONSE)
        fin_reponse(t);
    else if (genre == PANNE)
        panne(t);
    else
        lecture(t, phrase, debut, duree);
}

static void ecrire(const cJSON *o)
{
    char *s = tenu(cJSON_PrintUnformatted(o));
    puts(s);
    free(s);
}

static cJSON *lire_reglages(void)
{
    char *s = NULL;
    size_t n = 0;
    FILE *f = fopen(getenv("CONVERSATION") ? getenv("CONVERSATION") : "", "rb");
    if (!f || getdelim(&s, &n, '\0', f) < 0)
        mourir("CONVERSATION : fichier illisible");
    fclose(f);
    cJSON *r = cJSON_Parse(s);
    free(s);
    R.seuil = part(r, "seuil");
    R.seuil_coupure = part(r, "seuil_coupure");
    R.silence_max = part(r, "silence_max");
    R.trame = entier(r, "trame_ms", 1);
    R.debut = entier(r, "debut_ms", 0);
    R.coupure = entier(r, "coupure_ms", 0);
    R.silence = entier(r, "silence_ms", 0);
    R.parole_min = entier(r, "parole_min_ms", 0);
    R.mots_min = (int)entier(r, "mots_min", 0);
    R.premiere_max = (int)entier(r, "premiere_max", 1);
    R.phrase_max = (int)entier(r, "phrase_max", 1);
    R.memoire = (int)entier(r, "memoire", 1);
    R.secours = texte(r, "secours");
    R.inventions = champ(r, "inventions");
    R.abreviations = champ(r, "abreviations");
    if (*REFUS)
        mourir(REFUS);
    if (R.coupure < R.parole_min)                                  // Sinon, un bruit couperait la réponse, puis serait ignoré : plus personne ne parlerait.
        mourir("coupure_ms doit valoir au moins parole_min_ms");
    return r;
}

int main(void)
{
    cJSON *reglages = lire_reglages();
    MESSAGES = tenu(cJSON_CreateArray());
    char *ligne = NULL;
    size_t capacite = 0;
    for (long numero = 1; getline(&ligne, &capacite, stdin) >= 0; numero++) {
        if (!ligne[strspn(ligne, BLANCS)])
            continue;
        ORDRES = tenu(cJSON_CreateArray());
        *REFUS = '\0';
        cJSON *o = cJSON_Parse(ligne);
        if (o)
            recevoir(o);
        else
            refuser("illisible", "");
        if (*REFUS) {
            char message[128];
            snprintf(message, sizeof message, "ligne %ld : %s", numero, REFUS);
            cJSON *e = tenu(cJSON_CreateObject());
            cJSON_AddStringToObject(e, "erreur", message);
            cJSON_AddItemToArray(ORDRES, e);
        }
        const cJSON *ordre;
        cJSON_ArrayForEach(ordre, ORDRES)
            ecrire(ordre);
        fflush(stdout);
        cJSON_Delete(o);
        cJSON_Delete(ORDRES);
    }
    cJSON *bilan = tenu(cJSON_CreateObject());
    cJSON_AddStringToObject(bilan, "ordre", "bilan");
    nombre(bilan, "tours", NUMERO);
    nombre(bilan, "interrompus", INTERROMPUS);
    nombre(bilan, "ignores", IGNORES);
    ecrire(bilan);
    cJSON_Delete(bilan);
    if (TOUR.ouvert)
        liberer_tour();
    cJSON_Delete(MESSAGES);
    cJSON_Delete(reglages);
    free(ATTENDUS);
    free(ligne);
}
