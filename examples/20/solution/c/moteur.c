#define _GNU_SOURCE
#include "moteur.h"

#include <openssl/evp.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

/* ---- Outils JSON ---- */

cJSON *champ(const cJSON *objet, const char *nom)
{
    return cJSON_IsObject(objet) ? cJSON_GetObjectItemCaseSensitive(objet, nom) : NULL;
}

const char *chaine(const cJSON *objet, const char *nom)
{
    const char *v = cJSON_GetStringValue(champ(objet, nom));
    return v ? v : "";
}

cJSON *objet(const char *format, ...)
{
    cJSON *o = cJSON_CreateObject();
    va_list v;
    va_start(v, format);
    while (*format) {
        char nom[64];
        int n = (int)strcspn(format, " ");
        snprintf(nom, sizeof nom, "%.*s", n - 2, format);
        cJSON *valeur = NULL;
        switch (format[n - 1]) {
        case 's': valeur = cJSON_CreateString(va_arg(v, const char *)); break;
        case 'i': valeur = cJSON_CreateNumber(va_arg(v, int)); break;
        case 'b': valeur = cJSON_CreateBool(va_arg(v, int)); break;
        case 'j': valeur = va_arg(v, cJSON *); break;
        case 'c': valeur = cJSON_Duplicate(va_arg(v, const cJSON *), true); break;
        default: abort(); /* Une faute de frappe dans un format est une erreur de programme. */
        }
        cJSON_AddItemToObject(o, nom, valeur ? valeur : cJSON_CreateNull());
        format += n;
        format += strspn(format, " ");
    }
    va_end(v);
    return o;
}

/* ---- L'histoire ---- */

enum genre { COMMENCE = 1, TERMINE = 2, ACTIVITE = 10, REUSSITE = 12, RATE = 13, DELAI = 14, MINUTEUR = 17, SONNERIE = 18, MARQUE = 25, MESSAGE = 26 };

struct evenement {
    long id, lien; /* lien : le numéro de l'événement auquel celui-ci répond. */
    int genre;
    char *nom, *texte; /* texte : du JSON, ou le message d'une erreur. */
};

/* Un pas dans un message : le numéro du champ en Protocol Buffers, son nom en JSON. Un chemin finit par un pas vide. */
struct pas { int champ; const char *cle; };
#define DONNEE {1, "payloads"}, {2, "data"}
#define RAISON {{1, "failure"}, {1, "message"}}
#define NUMERO {2, "scheduledEventId"}

/* Où trouver ce qui nous intéresse. Les autres événements sont ignorés. */
static const struct forme {
    int genre;
    const char *type;
    struct pas details, nom, texte[4], lien;
} FORMES[] = {
    {COMMENCE, "WORKFLOW_EXECUTION_STARTED", {6, "workflowExecutionStartedEventAttributes"}, {28, "workflowId"}, {{6, "input"}, DONNEE}, {0}},
    {TERMINE, "WORKFLOW_EXECUTION_COMPLETED", {7, "workflowExecutionCompletedEventAttributes"}, {0}, {{0}}, {0}},
    {ACTIVITE, "ACTIVITY_TASK_SCHEDULED", {15, "activityTaskScheduledEventAttributes"}, {1, "activityId"}, {{0}}, {0}},
    {REUSSITE, "ACTIVITY_TASK_COMPLETED", {17, "activityTaskCompletedEventAttributes"}, {0}, {{1, "result"}, DONNEE}, NUMERO},
    {RATE, "ACTIVITY_TASK_FAILED", {18, "activityTaskFailedEventAttributes"}, {0}, RAISON, NUMERO},
    {DELAI, "ACTIVITY_TASK_TIMED_OUT", {19, "activityTaskTimedOutEventAttributes"}, {0}, RAISON, NUMERO},
    {MINUTEUR, "TIMER_STARTED", {20, "timerStartedEventAttributes"}, {1, "timerId"}, {{0}}, {0}},
    {SONNERIE, "TIMER_FIRED", {21, "timerFiredEventAttributes"}, {0}, {{0}}, {2, "startedEventId"}},
    {MARQUE, "MARKER_RECORDED", {25, "markerRecordedEventAttributes"}, {1, "markerName"}, {{0}}, {0}},
    {MESSAGE, "WORKFLOW_EXECUTION_SIGNALED", {26, "workflowExecutionSignaledEventAttributes"}, {1, "signalName"}, {{2, "input"}, DONNEE}, {0}},
};
enum { FORMES_N = sizeof FORMES / sizeof *FORMES };

static const char *type_de(int genre)
{
    for (int i = 0; i < FORMES_N; i++)
        if (FORMES[i].genre == genre)
            return FORMES[i].type;
    return "";
}

static void retenir(struct contexte *x, struct evenement e)
{
    if (x->nombre % 32 == 0 && !(x->histoire = realloc(x->histoire, (size_t)(x->nombre + 32) * sizeof e)))
        abort();
    x->histoire[x->nombre++] = e;
}

/* Une histoire reçue du serveur. */
static void lire_histoire(struct contexte *x, struct vue histoire)
{
    struct vue e;
    uint64_t rien;
    for (int numero; champ_suivant(&histoire, &numero, &rien, &e);)
        for (const struct forme *f = FORMES; numero == 1 && f < FORMES + FORMES_N; f++)
            if (f->genre == (int)lire_nombre(e, 3)) {
                struct vue d = lire_vue(e, f->details.champ), t = f->texte[0].cle ? d : (struct vue){0};
                for (const struct pas *p = f->texte; p->cle; p++)
                    t = lire_vue(t, p->champ);
                retenir(x, (struct evenement){(long)lire_nombre(e, 1), f->lien.cle ? (long)lire_nombre(d, f->lien.champ) : 0, f->genre, copier(f->nom.cle ? lire_vue(d, f->nom.champ) : (struct vue){0}), copier(t)});
            }
}

/* La base 64, sans oublier que l'entrée peut être mal formée. */
static char *decoder(const char *texte)
{
    size_t n = strlen(texte);
    unsigned char *clair = calloc(1, n / 4 * 3 + 4);
    int taille = EVP_DecodeBlock(clair, (const unsigned char *)texte, (int)n);
    if (taille >= 0) /* Le bourrage « = » est rendu sous forme de zéros. */
        clair[taille] = '\0';
    return (char *)clair;
}

/* Une histoire enregistrée dans un fichier. */
static void lire_fichier(struct contexte *x, const cJSON *histoire)
{
    const cJSON *e;
    cJSON_ArrayForEach(e, champ(histoire, "events")) for (const struct forme *f = FORMES; f < FORMES + FORMES_N; f++) if (!strcmp(chaine(e, "eventType") + strlen("EVENT_TYPE_"), f->type))
    {
        const cJSON *d = champ(e, f->details.cle), *t = f->texte[0].cle ? d : NULL;
        for (const struct pas *p = f->texte; p->cle; p++)
            t = champ(cJSON_IsArray(t) ? t->child : t, p->cle);
        const char *texte = cJSON_GetStringValue(t);
        bool donnee = f->texte[2].cle; /* Les données sont en base 64, les messages d'erreur en clair. */
        retenir(x, (struct evenement){atol(chaine(e, "eventId")), f->lien.cle ? atol(chaine(d, f->lien.cle)) : 0, f->genre, strdup(f->nom.cle ? chaine(d, f->nom.cle) : ""), texte && donnee ? decoder(texte) : strdup(texte ? texte : "")});
    }
}

/* ---- Le rejeu ---- */

static void vider(struct contexte *x)
{
    for (int i = 0; i < x->nombre; i++) {
        free(x->histoire[i].nom);
        free(x->histoire[i].texte);
    }
    free(x->histoire);
    free(x->ordres.o);
    cJSON_Delete(x->corbeille);
}

cJSON *confier(struct contexte *x, cJSON *o)
{
    if (o)
        cJSON_AddItemToArray(x->corbeille, o);
    return o;
}

const char *ident_workflow(const struct contexte *x) { return x->histoire[0].nom; }

const cJSON *entree_workflow(struct contexte *x) { return confier(x, cJSON_Parse(x->histoire[0].texte)); }

/* Le énième ordre déjà écrit dans l'histoire, ou NULL. */
static const struct evenement *ordre(const struct contexte *x, int rang)
{
    for (const struct evenement *e = x->histoire; e < x->histoire + x->nombre; e++)
        if ((e->genre == ACTIVITE || e->genre == MINUTEUR || e->genre == MARQUE || e->genre == TERMINE) && rang-- == 0)
            return e;
    return NULL;
}

/* Compare la demande à l'histoire. « deja » reçoit l'événement déjà écrit, ou NULL si la demande est nouvelle. Prend possession de l'attribut. */
static enum issue demander(struct contexte *x, enum genre genre, const char *nom, int commande, int numero, struct texte attribut, const struct evenement **deja)
{
    const struct evenement *e = ordre(x, x->rang++);
    struct texte o = {0};
    *deja = e;
    ecrire_nombre(&o, 1, (uint64_t)commande);
    ecrire_message(&o, numero, attribut);
    if (!e) {
        ecrire_message(&x->ordres, 2, o); /* 2 : le champ « commands » de la réponse. */
        x->nouvelles++;
        return FAIT;
    }
    free(o.o);
    if (e->genre == (int)genre && !strcmp(e->nom, nom))
        return FAIT;
    snprintf(x->raison, sizeof x->raison, "événement %ld : l'histoire dit %s %s, le code demande %s %s", e->id, type_de(e->genre), e->nom, type_de((int)genre), nom);
    return DIVERGENCE;
}

static const struct evenement *reponse_a(const struct contexte *x, const struct evenement *demande)
{
    for (const struct evenement *e = x->histoire; demande && e < x->histoire + x->nombre; e++)
        if (e->lien == demande->id)
            return e;
    return NULL;
}

enum issue activite(struct contexte *x, const char *type, cJSON *entree, struct reprise r, const cJSON **resultat)
{
    char nom[80], *json = cJSON_PrintUnformatted(entree);
    struct texte a = {0}, t = {0}, file = {0}, reprise = {0};
    const struct evenement *deja, *reponse;
    snprintf(nom, sizeof nom, "%d-%s", x->rang + 1, type);
    ecrire_texte(&t, 1, type);
    ecrire_texte(&file, 1, x->file);
    ecrire_message(&reprise, 1, ecrire_duree(200));
    ecrire_nombre(&reprise, 4, (uint64_t)r.essais);
    if (r.attente_max_ms)
        ecrire_message(&reprise, 3, ecrire_duree(r.attente_max_ms));
    ecrire_texte(&a, 1, nom);
    ecrire_message(&a, 2, t);
    ecrire_message(&a, 4, file);
    ecrire_message(&a, 6, ecrire_json(json));
    ecrire_message(&a, 9, ecrire_duree(r.delai_ms));
    ecrire_message(&a, 11, reprise);
    free(json);
    cJSON_Delete(entree);
    enum issue i = demander(x, ACTIVITE, nom, 1, 2, a, &deja);
    if (i != FAIT)
        return i;
    if (!(reponse = reponse_a(x, deja)))
        return SUSPENDU;
    if (reponse->genre != REUSSITE) {
        snprintf(x->raison, sizeof x->raison, "%s", reponse->texte);
        return ECHEC;
    }
    *resultat = confier(x, cJSON_Parse(reponse->texte));
    return FAIT;
}

enum issue attendre(struct contexte *x, const char *message, long long limite_ms, const cJSON **recu)
{
    char nom[32];
    struct texte a = {0};
    const struct evenement *deja;
    snprintf(nom, sizeof nom, "%d-limite", x->rang + 1);
    ecrire_texte(&a, 1, nom);
    ecrire_message(&a, 2, ecrire_duree(limite_ms));
    enum issue i = demander(x, MINUTEUR, nom, 3, 3, a, &deja);
    const struct evenement *sonnerie = reponse_a(x, deja);
    *recu = NULL;
    for (const struct evenement *e = x->histoire; i == FAIT && e < x->histoire + x->nombre; e++) {
        if (e == sonnerie) /* Le plus ancien des deux événements gagne, à chaque relecture. */
            return FAIT;
        if (e->genre == MESSAGE && !strcmp(e->nom, message)) {
            *recu = confier(x, cJSON_Parse(e->texte));
            return FAIT;
        }
    }
    return i == FAIT ? SUSPENDU : i;
}

bool rustine(struct contexte *x, const char *nom)
{
    const struct evenement *e = ordre(x, x->rang);
    struct texte a = {0};
    if (e && (e->genre != MARQUE || strcmp(e->nom, nom)))
        return false;
    ecrire_texte(&a, 1, nom);
    return demander(x, MARQUE, nom, 9, 10, a, &e) == FAIT;
}

/* Déroule le workflow aussi loin que l'histoire le permet. Faux : ce code ne peut pas traiter cette histoire. */
static bool derouler(struct contexte *x, workflow *w)
{
    cJSON *resultat = NULL;
    const struct evenement *deja;
    if (!x->nombre || x->histoire[0].genre != COMMENCE) {
        snprintf(x->raison, sizeof x->raison, "l'histoire n'a pas de début");
        return false;
    }
    enum issue i = w(x, &resultat);
    if (i == FAIT) {
        char *json = cJSON_PrintUnformatted(resultat);
        struct texte fin = {0};
        ecrire_message(&fin, 1, ecrire_json(json));
        i = demander(x, TERMINE, "", 4, 4, fin, &deja);
        free(json);
    }
    cJSON_Delete(resultat);
    const struct evenement *oublie = i == SUSPENDU || i == FAIT ? ordre(x, x->rang) : NULL;
    if (oublie)
        snprintf(x->raison, sizeof x->raison, "événement %ld : le code ne le demande plus", oublie->id);
    return !oublie && (i == FAIT || i == SUSPENDU);
}

bool rejouer(const char *fichier, workflow *w)
{
    struct contexte x = {.file = "", .etape = "", .corbeille = cJSON_CreateArray()};
    struct texte t = {0};
    char bloc[8192];
    FILE *f = fopen(fichier, "rb");
    for (size_t n; f && (n = fread(bloc, 1, sizeof bloc, f)) > 0;)
        ajouter(&t, bloc, n);
    if (f)
        fclose(f);
    cJSON *histoire = cJSON_Parse(t.o ? t.o : "");
    lire_fichier(&x, histoire);
    bool bon = derouler(&x, w);
    if (bon && x.nouvelles)
        bon = false, snprintf(x.raison, sizeof x.raison, "le code demande plus que l'histoire");
    if (!bon)
        fprintf(stderr, "%s\n", x.raison);
    cJSON_Delete(histoire);
    free(t.o);
    vider(&x);
    return bon;
}

/* ---- L'ouvrier ---- */

static struct texte jeton(struct vue tache)
{
    struct texte m = {0}, brut = {0};
    struct vue j = lire_vue(tache, 1);
    ajouter(&brut, j.o, j.n); /* Des octets quelconques : il peut contenir des zéros. */
    ecrire_message(&m, 1, brut);
    return m;
}

static bool repondre_question(struct canal *c, struct vue tache, const struct contexte *x, bool bon)
{
    struct texte m = jeton(tache);
    cJSON *etape = cJSON_CreateString(x->etape);
    char *json = cJSON_PrintUnformatted(etape);
    ecrire_nombre(&m, 2, bon ? 1 : 2);
    ecrire_message(&m, 3, ecrire_json(json));
    ecrire_texte(&m, 4, x->raison);
    ecrire_texte(&m, 6, "default");
    free(json);
    cJSON_Delete(etape);
    return appeler_serveur(c, "RespondQueryTaskCompleted", m, NULL);
}

/* Des questions peuvent aussi voyager avec une tâche ordinaire : une réponse par question, sous la même clé. */
static void joindre_reponses(struct texte *m, struct vue tache, const char *etape)
{
    struct vue q;
    uint64_t rien;
    cJSON *e = cJSON_CreateString(etape);
    char *json = cJSON_PrintUnformatted(e);
    for (int numero; champ_suivant(&tache, &numero, &rien, &q);)
        if (numero == 14) {
            struct texte entree = {0}, reponse = {0};
            char *cle = copier(lire_vue(q, 1));
            ecrire_texte(&entree, 1, cle);
            ecrire_nombre(&reponse, 1, 1);
            ecrire_message(&reponse, 2, ecrire_json(json));
            ecrire_message(&entree, 2, reponse);
            ecrire_message(m, 8, entree);
            free(cle);
        }
    free(json);
    cJSON_Delete(e);
}

static bool decider(const struct ouvrier *o, struct canal *c, struct vue tache)
{
    struct contexte x = {.file = o->file, .etape = "", .corbeille = cJSON_CreateArray()};
    char *type = copier(lire_vue(lire_vue(tache, 3), 1));
    bool bon = false, rendu;
    lire_histoire(&x, lire_vue(tache, 8));
    if (strcmp(type, o->type))
        snprintf(x.raison, sizeof x.raison, "workflow inconnu");
    else if (lire_vue(tache, 9).n)
        snprintf(x.raison, sizeof x.raison, "histoire en plusieurs pages : ce petit moteur ne les lit pas");
    else
        bon = derouler(&x, o->workflow);
    if (lire_vue(tache, 10).n) {
        rendu = repondre_question(c, tache, &x, bon);
    } else if (bon) {
        struct texte m = jeton(tache);
        ajouter(&m, x.ordres.o, x.ordres.n);
        joindre_reponses(&m, tache, x.etape);
        ecrire_texte(&m, 9, "default");
        rendu = appeler_serveur(c, "RespondWorkflowTaskCompleted", m, NULL);
    } else { /* L'exécution n'échoue pas : elle attend un code corrigé. */
        struct texte m = jeton(tache), raison = {0};
        fprintf(stderr, "%s\n", x.raison);
        ecrire_nombre(&m, 2, 24);
        ecrire_texte(&raison, 1, x.raison);
        ecrire_message(&m, 3, raison);
        ecrire_texte(&m, 6, "default");
        rendu = appeler_serveur(c, "RespondWorkflowTaskFailed", m, NULL) && false;
    }
    free(type);
    vider(&x);
    return rendu;
}

static bool agir(const struct ouvrier *o, struct canal *c, struct vue tache)
{
    char *type = copier(lire_vue(lire_vue(tache, 5), 1)), *json = copier(lire_vue(lire_vue(lire_vue(tache, 8), 1), 2));
    struct echec e = {.raison = "activité inconnue", .definitif = true};
    cJSON *entree = cJSON_Parse(json), *resultat = NULL;
    struct texte m = jeton(tache);
    for (int i = 0; o->actions[i].nom; i++)
        if (!strcmp(o->actions[i].nom, type)) {
            e = (struct echec){0};
            resultat = o->actions[i].faire(entree, &e);
        }
    free(json);
    if (resultat) {
        json = cJSON_PrintUnformatted(resultat);
        ecrire_message(&m, 2, ecrire_json(json));
        free(json);
    } else {
        struct texte raison = {0}, genre = {0};
        ecrire_nombre(&genre, 2, e.definitif);
        ecrire_texte(&raison, 1, e.raison);
        ecrire_message(&raison, 5, genre);
        ecrire_message(&m, 2, raison);
    }
    ecrire_texte(&m, 4, "default");
    bool rendu = appeler_serveur(c, resultat ? "RespondActivityTaskCompleted" : "RespondActivityTaskFailed", m, NULL);
    cJSON_Delete(entree);
    cJSON_Delete(resultat);
    free(type);
    return rendu;
}

void tourner(const struct ouvrier *o, bool decisions)
{
    struct canal c = {.adresse = o->adresse};
    while (true) {
        struct texte demande = {0}, file = {0}, recu = {0};
        ecrire_texte(&demande, 1, "default");
        ecrire_texte(&file, 1, o->file);
        ecrire_message(&demande, 2, file);
        ecrire_texte(&demande, 3, "ouvrier-c");
        bool bon = appeler_serveur(&c, decisions ? "PollWorkflowTaskQueue" : "PollActivityTaskQueue", demande, &recu);
        struct vue tache = {recu.o, recu.n};
        if (bon && lire_vue(tache, 1).n) /* Pas de jeton : une minute sans travail. On redemande. */
            bon = decisions ? decider(o, &c, tache) : agir(o, &c, tache);
        free(recu.o);
        if (!bon) /* Serveur absent, ou tâche déjà reprise par un autre. */
            usleep(500000);
    }
}
