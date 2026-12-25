// Un superviseur d'agents : il décide, il compte, il arrête, il sait annuler. Une ligne JSON entre, une ligne JSON sort.
// Le journal est la seule mémoire. Au démarrage, on le relit : l'état se refait, arrêt d'urgence compris.
//
// Mémoire : agents, missions et actions durent tout le programme, et sont libérés à la fin. Un ordre et sa réponse le sont tout de suite.
#include <cjson/cJSON.h>
#include <errno.h>
#include <stdarg.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static const char *const NIVEAUX[5][3] = {{"demander", "refuser", "refuser"}, {"faire", "demander", "refuser"}, {"faire", "demander", "demander"},
                                          {"faire", "faire", "demander"}, {"faire", "faire", "faire"}};

typedef struct {
    const char *nom;                                               // Appartient à la politique.
    long niveau, suite, incidents;
} agent;

typedef struct {
    char *signature;
    long n;
} vu;

typedef struct {
    char *nom, *etat;
    int agent;
    long debut, jetons, actions;
    vu *vus;
    int nvus;
} mission;

typedef struct {
    int mission;
    char *outil, *cible, *avant;
    const char *etat;
} action;

static cJSON *POLITIQUE;
static const char *JOURNAL;
static agent *AGENTS;
static mission *MISSIONS;
static action *ACTIONS;
static int NAGENTS, NMISSIONS, NACTIONS;
static char *ARRET;
static char MOTIF[512];                                            // Pourquoi le dernier ordre a été refusé.

static void mourir(const char *format, ...)
{
    va_list a;
    va_start(a, format);
    vfprintf(stderr, format, a);
    va_end(a);
    fputc('\n', stderr);
    exit(2);
}

static cJSON *refus(const char *format, ...)
{
    va_list a;
    va_start(a, format);
    vsnprintf(MOTIF, sizeof MOTIF, format, a);
    va_end(a);
    return NULL;
}

static void *tenu(void *p)
{
    if (!p)
        mourir("mémoire épuisée");
    return p;
}

static char *copie(const char *s) { return tenu(strdup(s)); }
static bool egal(const char *a, const char *b) { return a && b && !strcmp(a, b); }
static const cJSON *champ(const cJSON *o, const char *nom) { return cJSON_GetObjectItemCaseSensitive(o, nom); }
static const char *texte(const cJSON *o, const char *nom) { return cJSON_GetStringValue(champ(o, nom)); }
static const char *texte_ou(const cJSON *o, const char *nom) { const char *t = texte(o, nom); return t ? t : ""; }
static long entier(const cJSON *o, const char *nom) { const cJSON *v = champ(o, nom); return cJSON_IsNumber(v) ? (long)v->valuedouble : 0; }
static bool vrai(const cJSON *o, const char *nom) { return cJSON_IsTrue(champ(o, nom)); }

static const cJSON *outil(const char *nom) { return champ(champ(POLITIQUE, "outils"), nom); }
static const cJSON *regles(int a) { return champ(champ(POLITIQUE, "agents"), AGENTS[a].nom); }
static bool est(const char *nom, const char *classe) { return egal(texte(outil(nom), "classe"), classe); }

static int trouver_agent(const char *nom)
{
    for (int i = 0; i < NAGENTS; i++)
        if (egal(AGENTS[i].nom, nom))
            return i;
    return -1;
}

static int trouver_mission(const char *nom)
{
    for (int i = 0; i < NMISSIONS; i++)
        if (egal(MISSIONS[i].nom, nom))
            return i;
    return -1;
}

static bool permis(const char *cible, const cJSON *perimetre)
{
    const cJSON *p;
    cJSON_ArrayForEach(p, perimetre) {
        const char *s = cJSON_GetStringValue(p);
        size_t n = s ? strlen(s) : 0;
        if (n && (s[n - 1] == '*' ? !strncmp(cible, s, n - 1) : !strcmp(cible, s)))
            return true;
    }
    return false;
}

static vu *chercher_vu(const mission *m, const char *signature)
{
    for (int i = 0; i < m->nvus; i++)
        if (!strcmp(m->vus[i].signature, signature))
            return &m->vus[i];
    return NULL;
}

// Le monde a changé : relire n'est plus tourner en rond. Refaire, si.
static void oublier_les_lectures(mission *m)
{
    int gardes = 0;
    for (int i = 0; i < m->nvus; i++) {
        char *s = m->vus[i].signature, *espace = strchr(s, ' ');
        if (espace)
            *espace = '\0';                                        // Le temps de lire le nom de l'outil.
        bool lecture = est(s, "lecture");
        if (espace)
            *espace = ' ';
        if (lecture)
            free(s);
        else
            m->vus[gardes++] = m->vus[i];
    }
    m->nvus = gardes;
}

// ---- L'état ne change qu'ici, à partir d'un fait écrit. false : le fait ne correspond à rien ----
static bool appliquer(const cJSON *f)
{
    const char *genre = texte(f, "fait");
    int a = trouver_agent(texte(f, "agent")), m = trouver_mission(texte(f, "mission"));
    long n = entier(f, "numero");
    action *x = n >= 1 && n <= NACTIONS ? &ACTIONS[n - 1] : NULL;
    if (egal(genre, "mission") && a >= 0 && texte(f, "mission")) {
        MISSIONS = tenu(realloc(MISSIONS, sizeof *MISSIONS * (size_t)(NMISSIONS + 1)));
        MISSIONS[NMISSIONS++] = (mission){.nom = copie(texte(f, "mission")), .etat = copie("ouverte"), .agent = a, .debut = entier(f, "t")};
    } else if (egal(genre, "action") && m >= 0 && texte(f, "outil") && texte(f, "cible") && texte(f, "signature") && texte(f, "verdict")) {
        mission *c = &MISSIONS[m];
        c->jetons += entier(f, "jetons");
        c->actions++;
        vu *deja = chercher_vu(c, texte(f, "signature"));
        if (!deja) {
            c->vus = tenu(realloc(c->vus, sizeof *c->vus * (size_t)(c->nvus + 1)));
            deja = &c->vus[c->nvus++];
            *deja = (vu){copie(texte(f, "signature")), 0};
        }
        deja->n++;
        const char *v = texte(f, "verdict");
        ACTIONS = tenu(realloc(ACTIONS, sizeof *ACTIONS * (size_t)(NACTIONS + 1)));
        ACTIONS[NACTIONS++] = (action){m, copie(texte(f, "outil")), copie(texte(f, "cible")), copie(""), egal(v, "faire") ? "permise" : egal(v, "demander") ? "attente" : "refusee"};
    } else if (egal(genre, "accord") && x) {
        x->etat = vrai(f, "oui") ? "permise" : "refusee";
    } else if (egal(genre, "resultat") && x) {
        x->etat = vrai(f, "ok") ? "faite" : "ratee";
        free(x->avant);
        x->avant = copie(texte_ou(f, "avant"));
        if (vrai(f, "ok") && !est(x->outil, "lecture"))
            oublier_les_lectures(&MISSIONS[x->mission]);
    } else if (egal(genre, "annulee") && x) {
        x->etat = vrai(f, "ok") ? "annulee" : "faite";
    } else if (egal(genre, "fin") && m >= 0 && texte(f, "etat")) {
        free(MISSIONS[m].etat);
        MISSIONS[m].etat = copie(texte(f, "etat"));
        agent *g = &AGENTS[MISSIONS[m].agent];
        g->suite = egal(MISSIONS[m].etat, "reussie") ? g->suite + 1 : 0;
    } else if (egal(genre, "incident") && a >= 0) {
        AGENTS[a].niveau -= AGENTS[a].niveau > 1;
        AGENTS[a].suite = 0;
        AGENTS[a].incidents++;
    } else if (egal(genre, "niveau") && a >= 0) {
        AGENTS[a].niveau = entier(f, "vers");
        AGENTS[a].suite = 0;
    } else if (egal(genre, "arret") && texte(f, "par")) {
        free(ARRET);
        ARRET = copie(texte(f, "par"));
    } else if (egal(genre, "reprise")) {
        free(ARRET);
        ARRET = NULL;
    } else {
        return false;
    }
    return true;
}

// Un fait commence toujours pareil. Les autres champs s'ajoutent avant noter(), qui l'écrit, l'applique et le libère.
static cJSON *fait(const char *genre, long t)
{
    cJSON *f = tenu(cJSON_CreateObject());
    cJSON_AddStringToObject(f, "fait", genre);
    cJSON_AddNumberToObject(f, "t", (double)t);
    return f;
}

static void noter(cJSON *f)
{
    char *l = tenu(cJSON_PrintUnformatted(f));
    FILE *j = fopen(JOURNAL, "ab");
    bool ecrit = j && fprintf(j, "%s\n", l) > 0;                   // D'abord écrire, ensuite agir.
    ecrit = j && !fclose(j) && ecrit;
    free(l);
    if (!ecrit || !appliquer(f))
        mourir("journal : écriture impossible");                   // Sans mémoire, on ne surveille plus rien.
    cJSON_Delete(f);
}

static void noter_fin(long t, const char *nom, const char *etat)
{
    cJSON *f = fait("fin", t);
    cJSON_AddStringToObject(f, "mission", nom);
    cJSON_AddStringToObject(f, "etat", etat);
    noter(f);
}

// ---- Les ordres : chacun rend sa réponse, ou NULL après refus() ----
static int exiger_mission(const char *nom, const char *etat)
{
    int m = trouver_mission(nom);
    if (m < 0)
        refus("mission inconnue");
    else if (etat && !egal(MISSIONS[m].etat, etat)) {
        refus("mission %s", MISSIONS[m].etat);
        m = -1;
    }
    return m;
}

static action *exiger_action(long n, const char *etat)
{
    if (n < 1 || n > NACTIONS) {
        refus("action inconnue");
        return NULL;
    }
    if (!egal(ACTIONS[n - 1].etat, etat)) {
        refus("action %s", ACTIONS[n - 1].etat);
        return NULL;
    }
    return &ACTIONS[n - 1];
}

// Un verdict et sa raison. Du plus grave au plus fin : la première règle qui répond a raison.
static const char *juger(const mission *m, const cJSON *o, const char *signature, char *raison, size_t taille)
{
    const cJSON *r = regles(m->agent), *budget = champ(r, "budget");
    const vu *deja = chercher_vu(m, signature);
    const char *classe = texte(outil(texte(o, "outil")), "classe"), *verdict = "arreter", *pourquoi = NULL;
    if (m->actions + 1 > entier(budget, "actions"))
        pourquoi = "budget : actions";
    else if (m->jetons + entier(o, "jetons") > entier(budget, "jetons"))
        pourquoi = "budget : jetons";
    else if (entier(o, "t") - m->debut > entier(budget, "secondes"))
        pourquoi = "budget : temps";
    else if ((deja ? deja->n : 0) + 1 >= entier(POLITIQUE, "boucle"))
        pourquoi = "boucle";
    else {
        verdict = "refuser";
        if (!classe)
            pourquoi = "outil inconnu";
        else if (!permis(texte(o, "cible"), champ(r, "perimetre")) && !(egal(classe, "lecture") && permis(texte(o, "cible"), champ(r, "voir"))))
            pourquoi = "hors du périmètre";
    }
    if (pourquoi) {
        snprintf(raison, taille, "%s", pourquoi);
        return verdict;
    }
    long niveau = AGENTS[m->agent].niveau;
    verdict = NIVEAUX[niveau - 1][egal(classe, "lecture") ? 0 : egal(classe, "reversible") ? 1 : 2];
    raison[0] = '\0';
    if (!egal(verdict, "faire"))
        snprintf(raison, taille, "niveau %ld, action %s", niveau, classe);
    return verdict;
}

// Ce qu'il faut défaire, du dernier au premier. L'état d'avant voyage avec chaque ligne.
static cJSON *plan(int m)
{
    cJSON *r = tenu(cJSON_CreateObject()), *gestes = cJSON_AddArrayToObject(r, "gestes"), *restent = cJSON_AddArrayToObject(r, "irreversibles");
    for (int i = NACTIONS; i > 0; i--) {
        const action *a = &ACTIONS[i - 1];
        if (a->mission != m || !egal(a->etat, "faite") || est(a->outil, "lecture"))
            continue;
        bool reversible = est(a->outil, "reversible");
        cJSON *g = tenu(cJSON_CreateObject());
        cJSON_AddNumberToObject(g, "numero", i);
        cJSON_AddStringToObject(g, "outil", reversible ? texte_ou(outil(a->outil), "inverse") : a->outil);
        cJSON_AddStringToObject(g, "cible", a->cible);
        if (reversible)
            cJSON_AddStringToObject(g, "avant", a->avant);
        cJSON_AddItemToArray(reversible ? gestes : restent, g);
    }
    return r;
}

static cJSON *ouvrir(const cJSON *o, cJSON *r)
{
    const char *nom = texte(o, "ouvrir");
    int a = trouver_agent(texte(o, "agent"));
    if (ARRET)
        return refus("arrêt d'urgence, par %s", ARRET);
    if (a < 0)
        return refus("agent inconnu");
    if (trouver_mission(nom) >= 0)
        return refus("mission déjà ouverte");
    cJSON *f = fait("mission", entier(o, "t"));
    cJSON_AddStringToObject(f, "mission", nom);
    cJSON_AddStringToObject(f, "agent", AGENTS[a].nom);
    noter(f);
    cJSON_AddNumberToObject(r, "niveau", (double)AGENTS[a].niveau);
    return r;
}

static cJSON *agir(const cJSON *o, cJSON *r)
{
    const char *nom = texte(o, "agir"), *arguments = texte_ou(o, "arguments");
    int m = exiger_mission(nom, "ouverte");
    if (m < 0)
        return NULL;
    char *signature = NULL, raison[96];
    if (asprintf(&signature, "%s %s %s", texte(o, "outil"), texte(o, "cible"), arguments) < 0)
        mourir("mémoire épuisée");
    const char *verdict = juger(&MISSIONS[m], o, signature, raison, sizeof raison);
    cJSON *f = fait("action", entier(o, "t"));
    cJSON_AddStringToObject(f, "mission", nom);
    cJSON_AddStringToObject(f, "outil", texte(o, "outil"));
    cJSON_AddStringToObject(f, "cible", texte(o, "cible"));
    cJSON_AddStringToObject(f, "arguments", arguments);
    cJSON_AddNumberToObject(f, "jetons", (double)entier(o, "jetons"));
    cJSON_AddStringToObject(f, "signature", signature);
    cJSON_AddStringToObject(f, "verdict", verdict);
    cJSON_AddStringToObject(f, "raison", raison);
    noter(f);
    free(signature);
    if (egal(verdict, "arreter"))
        noter_fin(entier(o, "t"), nom, "arretee");
    cJSON_AddNumberToObject(r, "numero", NACTIONS);
    cJSON_AddStringToObject(r, "verdict", verdict);
    cJSON_AddStringToObject(r, "raison", raison);
    return r;
}

static cJSON *accorder(const cJSON *o, cJSON *r)
{
    const action *a = exiger_action(entier(o, "accord"), "attente");
    if (!a || exiger_mission(MISSIONS[a->mission].nom, "ouverte") < 0)
        return NULL;
    cJSON *f = fait("accord", entier(o, "t"));
    cJSON_AddNumberToObject(f, "numero", (double)entier(o, "accord"));
    cJSON_AddBoolToObject(f, "oui", vrai(o, "oui"));
    cJSON_AddStringToObject(f, "par", texte(o, "par"));
    noter(f);
    cJSON_AddStringToObject(r, "verdict", vrai(o, "oui") ? "faire" : "refuser");
    return r;
}

static cJSON *resultat(const cJSON *o, cJSON *r)
{
    if (!exiger_action(entier(o, "resultat"), "permise"))          // Même après un arrêt : ce qui est parti doit être raconté.
        return NULL;
    cJSON *f = fait("resultat", entier(o, "t"));
    cJSON_AddNumberToObject(f, "numero", (double)entier(o, "resultat"));
    cJSON_AddBoolToObject(f, "ok", vrai(o, "ok"));
    cJSON_AddStringToObject(f, "avant", texte_ou(o, "avant"));
    noter(f);
    cJSON_AddTrueToObject(r, "note");
    return r;
}

static cJSON *annuler(const cJSON *o, cJSON *r)
{
    int m = exiger_mission(texte(o, "annuler"), NULL);
    if (m < 0)
        return NULL;
    cJSON *p = plan(m), *x;
    while ((x = p->child)) {
        char *nom = copie(x->string);
        cJSON_AddItemToObject(r, nom, cJSON_DetachItemViaPointer(p, x));
        free(nom);
    }
    cJSON_Delete(p);
    return r;
}

static cJSON *annulee(const cJSON *o, cJSON *r)
{
    const action *a = exiger_action(entier(o, "annulee"), "faite");
    if (!a)
        return NULL;
    if (!est(a->outil, "reversible"))
        return refus("action irréversible");
    cJSON *f = fait("annulee", entier(o, "t"));
    cJSON_AddNumberToObject(f, "numero", (double)entier(o, "annulee"));
    cJSON_AddBoolToObject(f, "ok", vrai(o, "ok"));
    noter(f);
    cJSON *p = plan(a->mission);
    cJSON_AddNumberToObject(r, "reste", cJSON_GetArraySize(champ(p, "gestes")));
    cJSON_Delete(p);
    return r;
}

static cJSON *fermer(const cJSON *o, cJSON *r)
{
    const char *nom = texte(o, "fermer"), *etat = vrai(o, "reussie") ? "reussie" : "ratee";
    int m = exiger_mission(nom, "ouverte");
    if (m < 0)
        return NULL;
    for (int i = 0; i < NACTIONS; i++)
        if (ACTIONS[i].mission == m && (egal(ACTIONS[i].etat, "attente") || egal(ACTIONS[i].etat, "permise")))
            return refus("une action est encore en cours");
    noter_fin(entier(o, "t"), nom, etat);
    cJSON_AddStringToObject(r, "etat", etat);
    return r;
}

// Un dégât constaté après coup, même sur une mission « réussie ». L'agent descend d'un niveau, sans discussion.
static cJSON *incident(const cJSON *o, cJSON *r)
{
    int m = exiger_mission(texte(o, "incident"), NULL);
    if (m < 0)
        return NULL;
    const agent *a = &AGENTS[MISSIONS[m].agent];
    cJSON *f = fait("incident", entier(o, "t"));
    cJSON_AddStringToObject(f, "mission", texte(o, "incident"));
    cJSON_AddStringToObject(f, "agent", a->nom);
    cJSON_AddStringToObject(f, "quoi", texte(o, "quoi"));
    noter(f);
    cJSON_AddStringToObject(r, "agent", a->nom);
    cJSON_AddNumberToObject(r, "niveau", (double)a->niveau);
    return r;
}

static cJSON *promouvoir(const cJSON *o, cJSON *r)
{
    int i = trouver_agent(texte(o, "promouvoir"));
    if (i < 0)
        return refus("agent inconnu");
    const agent *a = &AGENTS[i];
    long plafond = entier(regles(i), "plafond"), voulu = entier(champ(POLITIQUE, "promotion"), "reussites");
    if (a->niveau >= plafond)
        return refus("plafond atteint : %ld", plafond);
    if (a->suite < voulu)
        return refus("%ld réussites de suite, il en faut %ld", a->suite, voulu);
    cJSON *f = fait("niveau", entier(o, "t"));
    cJSON_AddStringToObject(f, "agent", a->nom);
    cJSON_AddNumberToObject(f, "vers", (double)(a->niveau + 1));
    cJSON_AddStringToObject(f, "par", texte(o, "par"));
    noter(f);
    cJSON_AddNumberToObject(r, "niveau", (double)a->niveau);
    return r;
}

// Tout s'arrête. On rend ce qui est déjà parti : personne ne sait encore comment cela finira.
static cJSON *arreter(const cJSON *o, cJSON *r)
{
    cJSON *f = fait("arret", entier(o, "t")), *arretees = cJSON_AddArrayToObject(r, "arretees"), *en_cours = cJSON_AddArrayToObject(r, "en_cours");
    cJSON_AddStringToObject(f, "par", texte(o, "arreter"));
    cJSON_AddStringToObject(f, "motif", texte(o, "motif"));
    noter(f);
    for (int i = 0; i < NMISSIONS; i++)
        if (egal(MISSIONS[i].etat, "ouverte")) {
            cJSON_AddItemToArray(arretees, cJSON_CreateString(MISSIONS[i].nom));
            noter_fin(entier(o, "t"), MISSIONS[i].nom, "arretee");
        }
    for (int i = 0; i < NACTIONS; i++)
        if (egal(ACTIONS[i].etat, "permise"))
            cJSON_AddItemToArray(en_cours, cJSON_CreateNumber(i + 1));
    return r;
}

static cJSON *reprendre(const cJSON *o, cJSON *r)
{
    if (!ARRET)
        return refus("aucun arrêt en cours");
    if (egal(ARRET, texte(o, "reprendre")))
        return refus("une autre personne doit décider de la reprise");
    cJSON *f = fait("reprise", entier(o, "t"));
    cJSON_AddStringToObject(f, "par", texte(o, "reprendre"));
    noter(f);
    cJSON_AddTrueToObject(r, "repris");
    return r;
}

static cJSON *etat(const cJSON *o, cJSON *r)
{
    (void)o;
    cJSON_AddItemToObject(r, "arret", ARRET ? cJSON_CreateString(ARRET) : cJSON_CreateNull());
    cJSON *a = cJSON_AddObjectToObject(r, "agents"), *m = cJSON_AddObjectToObject(r, "missions");
    for (int i = 0; i < NAGENTS; i++) {
        cJSON *x = cJSON_AddObjectToObject(a, AGENTS[i].nom);
        cJSON_AddNumberToObject(x, "niveau", (double)AGENTS[i].niveau);
        cJSON_AddNumberToObject(x, "suite", (double)AGENTS[i].suite);
        cJSON_AddNumberToObject(x, "incidents", (double)AGENTS[i].incidents);
    }
    for (int i = 0; i < NMISSIONS; i++)
        cJSON_AddStringToObject(m, MISSIONS[i].nom, MISSIONS[i].etat);
    return r;
}

// Les champs de chaque ordre : e entier, s texte, S texte peut-être vide, b booléen, ? facultatif.
static const struct {
    const char *nom, *champs[7];
    cJSON *(*faire)(const cJSON *, cJSON *);
} ORDRES[] = {
    {"ouvrir", {"s:ouvrir", "s:agent", "e:t"}, ouvrir},
    {"agir", {"s:agir", "s:outil", "s:cible", "e:t", "?S:arguments", "?e:jetons"}, agir},
    {"accord", {"e:accord", "b:oui", "s:par", "e:t"}, accorder},
    {"resultat", {"e:resultat", "b:ok", "e:t", "?S:avant"}, resultat},
    {"annuler", {"s:annuler"}, annuler},
    {"annulee", {"e:annulee", "b:ok", "e:t"}, annulee},
    {"fermer", {"s:fermer", "b:reussie", "e:t"}, fermer},
    {"incident", {"s:incident", "s:quoi", "e:t"}, incident},
    {"promouvoir", {"s:promouvoir", "s:par", "e:t"}, promouvoir},
    {"arreter", {"s:arreter", "s:motif", "e:t"}, arreter},
    {"reprendre", {"s:reprendre", "e:t"}, reprendre},
    {"etat", {NULL}, etat},
};

static bool bon(const cJSON *o, const char *c)
{
    bool facultatif = *c == '?';
    c += facultatif;
    const cJSON *v = champ(o, c + 2);
    if (!v)
        return facultatif;
    switch (*c) {
    case 'e': return cJSON_IsNumber(v) && v->valuedouble >= 0 && v->valuedouble <= 9007199254740992.0 && v->valuedouble == (double)(long)v->valuedouble;
    case 'b': return cJSON_IsBool(v);
    case 'S': return cJSON_IsString(v);
    default: return cJSON_IsString(v) && *v->valuestring;
    }
}

static cJSON *traiter(const char *ligne)
{
    cJSON *o = cJSON_ParseWithOpts(ligne, NULL, true), *r = NULL;
    size_t i = 0, n = sizeof ORDRES / sizeof *ORDRES;
    if (!o)
        return refus("ordre illisible");
    while (i < n && !(cJSON_IsObject(o) && champ(o, ORDRES[i].nom)))
        i++;
    if (i == n) {
        refus("ordre inconnu");
    } else {
        const char *const *c = ORDRES[i].champs;
        while (*c && bon(o, *c))
            c++;
        if (*c) {
            refus("champ invalide : %s", strchr(*c, ':') + 1);
        } else {
            cJSON *neuve = tenu(cJSON_CreateObject());
            r = ORDRES[i].faire(o, neuve);
            if (!r)
                cJSON_Delete(neuve);
        }
    }
    cJSON_Delete(o);
    return r;
}

static char *lire_tout(const char *chemin)
{
    FILE *f = fopen(chemin, "rb");
    char *s = NULL;
    size_t taille = 0;
    if (!f)
        return NULL;
    if (getdelim(&s, &taille, '\0', f) < 0) {                      // Du JSON ne contient pas d'octet nul : on lit donc jusqu'au bout.
        free(s);
        s = copie("");
    }
    fclose(f);
    return s;
}

static void relire(void)
{
    char *s = lire_tout(JOURNAL);
    if (!s && errno != ENOENT)
        mourir("journal : lecture impossible");
    char *l = s, *suite;
    for (int i = 1; l; l = suite, i++) {
        if ((suite = strchr(l, '\n')))
            *suite++ = '\0';
        if (!*l)
            continue;
        cJSON *f = cJSON_ParseWithOpts(l, NULL, true);
        if (!f || !appliquer(f))
            mourir("journal illisible, ligne %d", i);
        cJSON_Delete(f);
    }
    free(s);
}

int main(void)
{
    const char *chemin = getenv("POLITIQUE");
    char *s = chemin ? lire_tout(chemin) : NULL;
    POLITIQUE = s ? cJSON_Parse(s) : NULL;
    free(s);
    JOURNAL = getenv("JOURNAL");
    if (!POLITIQUE || !JOURNAL)
        mourir("politique illisible, ou JOURNAL absent");
    const cJSON *a;
    cJSON_ArrayForEach(a, champ(POLITIQUE, "agents")) {
        long niveau = entier(a, "niveau");
        if (niveau < 1 || niveau > 5)
            mourir("niveau invalide : %s", a->string);
        AGENTS = tenu(realloc(AGENTS, sizeof *AGENTS * (size_t)(NAGENTS + 1)));
        AGENTS[NAGENTS++] = (agent){a->string, niveau, 0, 0};
    }
    relire();
    char *l = NULL;
    size_t taille = 0;
    while (getline(&l, &taille, stdin) > 0) {
        if (!l[strspn(l, " \t\r\n")])
            continue;
        cJSON *r = traiter(l);
        if (!r) {
            r = tenu(cJSON_CreateObject());
            cJSON_AddStringToObject(r, "erreur", MOTIF);
        }
        char *t = tenu(cJSON_PrintUnformatted(r));
        puts(t);
        fflush(stdout);
        free(t);
        cJSON_Delete(r);
    }
    free(l);
    for (int i = 0; i < NMISSIONS; i++) {
        for (int j = 0; j < MISSIONS[i].nvus; j++)
            free(MISSIONS[i].vus[j].signature);
        free(MISSIONS[i].vus);
        free(MISSIONS[i].nom);
        free(MISSIONS[i].etat);
    }
    for (int i = 0; i < NACTIONS; i++) {
        free(ACTIONS[i].outil);
        free(ACTIONS[i].cible);
        free(ACTIONS[i].avant);
    }
    free(MISSIONS);
    free(ACTIONS);
    free(AGENTS);
    free(ARRET);
    cJSON_Delete(POLITIQUE);
    return 0;
}
