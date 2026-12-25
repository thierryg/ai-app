/* Un petit opérateur GitOps : lire ce que l'on veut, regarder ce qui est, réduire l'écart. Puis recommencer. */
#define _GNU_SOURCE
#include "gitops.h"

#include <math.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

enum sante { SAIN, EN_COURS, DEGRADE }; /* Du meilleur au pire : le pire l'emporte. */

static const char *application;
static bool reparer, elaguer;

struct tour {
    cJSON *actions;
    enum sante pire;
    bool bloque, ecart; /* Un refus ou un échec ; un écart seulement signalé. */
};

/* Tout ce que l'on demande est-il là ? Le serveur ajoute des dizaines de champs : ils ne nous regardent pas. */
static bool couvre(const cJSON *voulu, const cJSON *reel)
{
    if (cJSON_IsNull(voulu))
        return !reel || cJSON_IsNull(reel);
    if (!reel)
        return false;
    if (cJSON_IsObject(voulu)) {
        for (const cJSON *v = voulu->child; v; v = v->next)
            if (!couvre(v, champ(reel, v->string)))
                return false;
        return cJSON_IsObject(reel);
    }
    if (cJSON_IsArray(voulu)) {
        const cJSON *v = voulu->child, *r = reel->child;
        for (; v && r && cJSON_IsArray(reel); v = v->next, r = r->next)
            if (!couvre(v, r))
                return false;
        return cJSON_IsArray(reel) && !v && !r;
    }
    return cJSON_Compare(voulu, reel, true);
}

static double nombre(const cJSON *o, const char *cle, double defaut)
{
    const cJSON *v = champ(o, cle);
    return cJSON_IsNumber(v) ? v->valuedouble : defaut;
}

static bool dit(const cJSON *o, const char *cle, const char *texte)
{
    const char *t = cJSON_GetStringValue(champ(o, cle));
    return t && !strcmp(t, texte);
}

static enum sante sante(const cJSON *o)
{
    const cJSON *etat = champ(o, "status"), *c;
    cJSON_ArrayForEach(c, champ(etat, "conditions"))
        if (dit(c, "type", "Progressing") && dit(c, "status", "False"))
            return DEGRADE;
    if (nombre(etat, "observedGeneration", 0) < nombre(champ(o, "metadata"), "generation", 0))
        return EN_COURS; /* Cet état parle encore de la version d'avant. */
    double voulues = nombre(champ(o, "spec"), "replicas", 1), a_jour = nombre(etat, "updatedReplicas", 0);
    return a_jour >= voulues && nombre(etat, "availableReplicas", 0) >= voulues && nombre(etat, "replicas", 0) <= a_jour ? SAIN : EN_COURS;
}

static void noter(struct tour *t, const char *geste, int sorte, const char *nom)
{
    char objet[128];
    cJSON *a = cJSON_CreateObject();
    snprintf(objet, sizeof objet, "%s/%s", sortes[sorte].nom, nom);
    cJSON_AddStringToObject(a, "geste", geste);
    cJSON_AddStringToObject(a, "objet", objet);
    cJSON_AddItemToArray(t->actions, a);
    t->bloque |= !strcmp(geste, "refuser") || !strcmp(geste, "echouer");
    t->ecart |= !strcmp(geste, "signaler");
}

/* Faux : le cluster ne répond pas, et le tour s'arrête. Un refus, lui, ne concerne que cet objet. */
static bool traiter(struct tour *t, const struct voulu *v)
{
    cJSON *reel = NULL;
    const char *geste = NULL;
    int code = lire(v->sorte, v->nom, &reel);
    if (code == INJOIGNABLE)
        return false;
    if (refus(code)) {
        geste = "echouer";
    } else if (!reel) {
        geste = "creer";
    } else if (*meta(reel, NULL, "deletionTimestamp")) { /* Il part. On le recréera au prochain tour. */
        t->pire = t->pire > EN_COURS ? t->pire : EN_COURS;
        cJSON_Delete(reel);
        return true;
    } else if (strcmp(meta(reel, "labels", ETIQUETTE), application)) {
        geste = "refuser"; /* Quelqu'un d'autre l'a créé : on n'y touche pas. */
    } else if (strcmp(meta(reel, "annotations", EMPREINTE), meta(v->objet, "annotations", EMPREINTE))) {
        geste = "mettre_a_jour"; /* Le dossier a changé. */
    } else if (!couvre(v->objet, reel)) {
        geste = reparer ? "reparer" : "signaler"; /* Le cluster a changé, pas le dossier. */
    }
    bool ecrire = geste && strcmp(geste, "echouer") && strcmp(geste, "refuser") && strcmp(geste, "signaler");
    if (ecrire) {
        cJSON_Delete(reel);
        code = appliquer(v->sorte, v->objet, &reel);
        if (code == INJOIGNABLE)
            return false;
        if (refus(code))
            geste = "echouer";
    }
    if (geste)
        noter(t, geste, v->sorte, v->nom);
    if (v->sorte == DEPLOYMENT && !refus(code) && !(geste && !strcmp(geste, "refuser"))) {
        enum sante s = sante(reel);
        t->pire = s > t->pire ? s : t->pire;
    }
    cJSON_Delete(reel);
    return true;
}

static bool est_voulu(const struct voulus *lus, int sorte, const char *nom)
{
    for (size_t i = 0; i < lus->n; i++)
        if (lus->v[i].sorte == sorte && !strcmp(lus->v[i].nom, nom))
            return true;
    return false;
}

/* Rend le dernier code HTTP, ou INJOIGNABLE. */
static int retirer(struct tour *t, const struct voulus *lus)
{
    for (int sorte = SORTES - 1; sorte >= 0; sorte--) {
        cJSON *liste = NULL, *o;
        int code = les_notres(sorte, application, &liste);
        for (o = refus(code) || code == INJOIGNABLE ? NULL : liste->child; o; o = o->next) {
            const char *nom = meta(o, NULL, "name");
            if (est_voulu(lus, sorte, nom) || *meta(o, NULL, "deletionTimestamp"))
                continue;
            if (!strcmp(meta(o, "annotations", GARDER), "true")) {
                noter(t, "garder", sorte, nom);
            } else if (!elaguer) {
                noter(t, "signaler", sorte, nom);
            } else {
                int fait = supprimer(sorte, o);
                if (fait == INJOIGNABLE) {
                    code = fait;
                    break;
                }
                noter(t, refus(fait) ? "echouer" : "supprimer", sorte, nom);
            }
        }
        cJSON_Delete(liste);
        if (refus(code) || code == INJOIGNABLE)
            return code;
    }
    return 200;
}

static cJSON *bilan(struct tour *t, const char *etat, const char *sante, const char *raison)
{
    cJSON *b = cJSON_CreateObject();
    cJSON_AddStringToObject(b, "etat", etat);
    cJSON_AddStringToObject(b, "sante", sante);
    cJSON_AddItemToObject(b, "actions", t->actions);
    if (raison)
        cJSON_AddStringToObject(b, "raison", raison);
    return b;
}

static cJSON *un_tour(const char *dossier)
{
    static const char *const SANTES[] = {"sain", "en_cours", "degrade"};
    struct tour t = {.actions = cJSON_CreateArray()};
    struct voulus lus;
    char raison[512];
    if (!dossier_lire(dossier, cluster_espace(), application, &lus, raison, sizeof raison))
        return bilan(&t, "invalide", "inconnu", raison);
    int code = 200;
    for (size_t i = 0; i < lus.n && code == 200; i++)
        if (!traiter(&t, &lus.v[i]))
            code = INJOIGNABLE;
    if (code == 200 && !t.bloque) /* On ne retire rien tant que le neuf n'est pas en place. */
        code = retirer(&t, &lus);
    dossier_liberer(&lus);
    if (code == INJOIGNABLE)
        return bilan(&t, "injoignable", "inconnu", cluster_panne());
    if (refus(code)) {
        snprintf(raison, sizeof raison, "HTTP %d", code);
        return bilan(&t, "erreur", "inconnu", raison);
    }
    return bilan(&t, t.bloque ? "erreur" : t.ecart ? "ecart" : "synchro", SANTES[t.pire], NULL);
}

static const char *exige(const char *nom)
{
    const char *v = getenv(nom);
    if (!v || !*v) {
        fprintf(stderr, "%s est obligatoire\n", nom);
        exit(4);
    }
    return v;
}

static bool permis(const char *nom)
{
    const char *v = getenv(nom);
    return !v || strcmp(v, "0");
}

static int code_de(const char *etat)
{
    return !strcmp(etat, "synchro") ? 0 : !strcmp(etat, "invalide") ? 2 : !strcmp(etat, "injoignable") ? 3 : 1;
}

int main(int argc, char **argv)
{
    if (argc != 2) {
        fprintf(stderr, "usage : reconcilier DOSSIER\n");
        return 4;
    }
    sigset_t signaux; /* Bloqués, ils attendent leur tour dans sigtimedwait : aucun n'est perdu. */
    sigemptyset(&signaux);
    sigaddset(&signaux, SIGTERM);
    sigaddset(&signaux, SIGINT);
    sigprocmask(SIG_BLOCK, &signaux, NULL);
    application = exige("APPLICATION");
    reparer = permis("REPARER");
    elaguer = permis("ELAGUER");
    cluster_ouvrir(exige("KUBE_URL"), exige("ESPACE"));
    const char *p = getenv("PERIODE_S");
    double periode = p ? strtod(p, NULL) : 0, entiere;
    struct timespec delai = {.tv_nsec = (long)(modf(periode, &entiere) * 1e9)};
    delai.tv_sec = (time_t)entiere;
    char *derniere = NULL;
    int sortie = 0;
    for (;;) {
        cJSON *b = un_tour(argv[1]);
        char *ligne = cJSON_PrintUnformatted(b);
        sortie = code_de(cJSON_GetStringValue(champ(b, "etat")));
        cJSON_Delete(b);
        if (!derniere || strcmp(ligne, derniere)) { /* Un opérateur bavard n'est plus lu. */
            puts(ligne);
            fflush(stdout);
        }
        free(derniere);
        derniere = ligne;
        if (periode <= 0)
            break;
        if (sigtimedwait(&signaux, NULL, &delai) > 0) {
            sortie = 0;
            break;
        }
    }
    free(derniere);
    cluster_fermer();
    return sortie;
}
