/* Une conversation, et l'exécution en cours. Une seule à la fois. */
#define _GNU_SOURCE
#include "console.h"

#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>

static struct fil *fils;
static pthread_mutex_t verrou_fils = PTHREAD_MUTEX_INITIALIZER; /* Protège la liste. Chaque fil a son propre verrou. */

/* ---- L'exécution ---- */

struct execution *nouvelle_execution(void)
{
    struct execution *x = calloc(1, sizeof *x);
    pthread_mutex_init(&x->verrou, NULL);
    pthread_cond_init(&x->change, NULL);
    x->tenue = 1;
    return x;
}

void lacher(struct execution *x)
{
    pthread_mutex_lock(&x->verrou);
    bool dernier = --x->tenue == 0;
    pthread_mutex_unlock(&x->verrou);
    if (!dernier)
        return;
    for (int i = 0; i < x->nombre; i++)
        free(x->lignes[i]);
    free(x->lignes);
    pthread_mutex_destroy(&x->verrou);
    pthread_cond_destroy(&x->change);
    free(x);
}

static void ajouter_ligne(struct execution *x, char *ligne) /* Verrou pris. */
{
    if (x->nombre % 64 == 0 && !(x->lignes = realloc(x->lignes, (size_t)(x->nombre + 64) * sizeof *x->lignes)))
        abort();
    x->lignes[x->nombre++] = ligne;
}

void emettre(struct fil *f, const char *genre, cJSON *champs)
{
    struct execution *x = f->execution;
    pthread_mutex_lock(&x->verrou);
    cJSON_AddStringToObject(champs, "type", genre);
    cJSON_AddNumberToObject(champs, "timestamp", (double)maintenant());
    cJSON_AddItemToObject(champs, "metadata", objet("seq:i", (long long)x->nombre));
    ajouter_ligne(x, cJSON_PrintUnformatted(champs));
    pthread_cond_broadcast(&x->change);
    pthread_mutex_unlock(&x->verrou);
    cJSON_Delete(champs);
}

/* Tout depuis le début, puis la suite. Un retardataire voit exactement la même chose que les autres. */
void diffuser(struct fil *f, const struct requete *r)
{
    pthread_mutex_lock(&f->verrou);
    struct execution *x = f->execution; /* Cette exécution-là, même si une autre commence ensuite. */
    pthread_mutex_lock(&x->verrou);
    x->tenue++;
    pthread_mutex_unlock(&x->verrou);
    pthread_mutex_unlock(&f->verrou);
    bool fini = false, present = commencer_flux(r, "X-Accel-Buffering: no\r\n");
    for (int rang = 0; present && !fini;) {
        struct texte t = {0};
        struct timespec limite;
        clock_gettime(CLOCK_REALTIME, &limite);
        limite.tv_sec += 15;
        pthread_mutex_lock(&x->verrou);
        while (rang == x->nombre && !x->finie)
            if (pthread_cond_timedwait(&x->change, &x->verrou, &limite))
                break;
        for (; rang < x->nombre; rang++) {
            ajouter(&t, "data: ", 6);
            ajouter(&t, x->lignes[rang], strlen(x->lignes[rang]));
            ajouter(&t, "\n\n", 2);
        }
        fini = x->finie;
        pthread_mutex_unlock(&x->verrou); /* Jamais de verrou pendant un envoi : un lecteur lent bloquerait l'agent. */
        if (t.texte)
            present = envoyer(r->prise, t.texte, t.longueur);
        else if (!fini)
            present = envoyer(r->prise, ": toujours la\n\n", 15); /* Un commentaire, pour que personne ne coupe une ligne muette. */
        free(t.texte);
    }
    lacher(x); /* Le lecteur est parti ? L'exécution, elle, continue. */
}

/* ---- Le fil ---- */

bool identifiant_correct(const char *texte)
{
    size_t n = strlen(texte);
    return n >= 1 && n <= 64 && strspn(texte, "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_") == n;
}

static cJSON *lire_fichier(const char *chemin)
{
    struct texte t = {0};
    char bloc[8192];
    FILE *f = fopen(chemin, "rb");
    for (size_t n; f && (n = fread(bloc, 1, sizeof bloc, f)) > 0;)
        ajouter(&t, bloc, n);
    if (f)
        fclose(f);
    cJSON *lu = t.texte ? cJSON_Parse(t.texte) : NULL;
    free(t.texte);
    return lu;
}

static struct fil *charger(const char *ident, const char *fichier)
{
    struct fil *f = calloc(1, sizeof *f);
    cJSON *garde = lire_fichier(fichier);
    const cJSON *e;
    snprintf(f->ident, sizeof f->ident, "%s", ident);
    snprintf(f->fichier, sizeof f->fichier, "%s", fichier);
    pthread_mutex_init(&f->verrou, NULL);
    f->execution = nouvelle_execution();
    f->execution->finie = true;
    f->reprise = strdup(chaine(garde, "reprise"));
    cJSON_ArrayForEach(e, champ(garde, "evenements")) ajouter_ligne(f->execution, cJSON_PrintUnformatted(e));
    f->messages = garde ? cJSON_DetachItemFromObject(garde, "messages") : cJSON_CreateArray();
    f->attente = garde ? cJSON_DetachItemFromObject(garde, "attente") : cJSON_CreateArray();
    f->etat = garde ? cJSON_DetachItemFromObject(garde, "etat") : objet("tour:i lectures:j actions:j", 0LL, cJSON_CreateArray(), cJSON_CreateArray());
    cJSON_Delete(garde);
    return f;
}

struct fil *trouver_fil(const char *ident, bool creer, struct arret *e)
{
    char fichier[1024];
    if (!identifiant_correct(ident)) { /* Il devient un nom de fichier : on le contrôle avant tout. */
        refuser(e, 400, "threadId : lettres, chiffres, - et _, 64 au plus");
        return NULL;
    }
    snprintf(fichier, sizeof fichier, "%s/%s.json", reglage("DOSSIER", "."), ident);
    pthread_mutex_lock(&verrou_fils);
    struct fil *f = fils;
    while (f && strcmp(f->ident, ident))
        f = f->suivant;
    if (!f && (creer || !access(fichier, R_OK))) {
        f = charger(ident, fichier);
        f->suivant = fils;
        fils = f;
    }
    pthread_mutex_unlock(&verrou_fils);
    if (!f)
        refuser(e, 404, "conversation inconnue");
    return f;
}

/* Sur le disque d'abord. Le fil n'est disponible qu'ensuite. */
void ranger(struct fil *f)
{
    struct execution *x = f->execution;
    char brouillon[1100];
    cJSON *evenements = cJSON_CreateArray();
    for (int i = 0; i < x->nombre; i++) /* Seule cette exécution ajoute des lignes : la lecture est sans danger. */
        cJSON_AddItemToArray(evenements, cJSON_CreateRaw(x->lignes[i]));
    cJSON *garde = objet("messages:c etat:c attente:c reprise:s evenements:j", f->messages, f->etat, f->attente, f->reprise, evenements);
    char *texte = cJSON_PrintUnformatted(garde);
    snprintf(brouillon, sizeof brouillon, "%s.tmp", f->fichier);
    FILE *sortie = fopen(brouillon, "wb");
    bool ecrit = sortie && fputs(texte, sortie) >= 0;
    ecrit = sortie && !fclose(sortie) && ecrit && !rename(brouillon, f->fichier); /* L'ancien fichier ou le nouveau, jamais une moitié. */
    if (!ecrit)
        perror("conversation non gardée");
    free(texte);
    cJSON_Delete(garde);
    pthread_mutex_lock(&f->verrou);
    f->actif = false;
    pthread_mutex_lock(&x->verrou);
    x->finie = true;
    pthread_cond_broadcast(&x->change);
    pthread_mutex_unlock(&x->verrou);
    pthread_mutex_unlock(&f->verrou);
}

bool annuler(struct fil *f, struct arret *e)
{
    pthread_mutex_lock(&f->verrou);
    bool actif = f->actif;
    if (actif)
        atomic_store(&f->stop, true); /* L'appel au modèle surveille cette marque : il coupe la connexion, et le calcul s'arrête. */
    pthread_mutex_unlock(&f->verrou);
    return actif || refuser(e, 409, "aucune exécution en cours");
}

/* Émet un début, et retient la fin à émettre. */
void ouvrir(struct fil *f, const char *debut, const char *fin, cJSON *champs)
{
    static const char *const RETENUS[] = {"messageId", "toolCallId", "stepName"};
    cJSON *reste = cJSON_CreateObject();
    if (f->nombre_ouverts == OUVERTS_MAX)
        abort(); /* Trois au plus en pratique : au-delà, c'est une erreur de programme. */
    for (int i = 0; i < 3; i++)
        if (champ(champs, RETENUS[i]))
            cJSON_AddStringToObject(reste, RETENUS[i], chaine(champs, RETENUS[i]));
    f->ouverts[f->nombre_ouverts].fin = fin;
    f->ouverts[f->nombre_ouverts++].champs = reste;
    emettre(f, debut, champs);
}

bool fermer(struct fil *f)
{
    if (!f->nombre_ouverts)
        return false;
    f->nombre_ouverts--;
    emettre(f, f->ouverts[f->nombre_ouverts].fin, f->ouverts[f->nombre_ouverts].champs);
    return true;
}

void modifier(struct fil *f, const char *cle, bool ajout, cJSON *valeur)
{
    char chemin[64];
    snprintf(chemin, sizeof chemin, "/%s%s", cle, ajout ? "/-" : "");
    emettre(f, "STATE_DELTA", objet("delta:j", liste(objet("op:s path:s value:c", ajout ? "add" : "replace", chemin, valeur))));
    if (ajout)
        cJSON_AddItemToArray(champ(f->etat, cle), valeur);
    else
        cJSON_ReplaceItemInObjectCaseSensitive(f->etat, cle, valeur);
}

/* Donne au modèle, et à la page, le résultat d'un appel d'outil. */
void rendre(struct fil *f, const char *appel, cJSON *contenu)
{
    char id[IDENT], *texte = canon(contenu);
    identifiant(id);
    cJSON_AddItemToArray(f->messages, objet("id:s role:s toolCallId:s content:s", id, "tool", appel, texte));
    emettre(f, "TOOL_CALL_RESULT", objet("messageId:s toolCallId:s content:s role:s", id, appel, texte, "tool"));
    free(texte);
    cJSON_Delete(contenu);
}

/* Un appel sans résultat rendrait la conversation illisible pour le modèle. */
void solder(struct fil *f)
{
    const cJSON *m, *a, *r;
    cJSON *nouveaux = cJSON_CreateArray(), *n;
    cJSON_ArrayForEach(m, f->messages) cJSON_ArrayForEach(a, champ(m, "toolCalls"))
    {
        bool rendu = false;
        char id[IDENT];
        cJSON_ArrayForEach(r, f->messages) rendu = rendu || !strcmp(chaine(r, "toolCallId"), chaine(a, "id"));
        identifiant(id);
        if (!rendu)
            cJSON_AddItemToArray(nouveaux, objet("id:s role:s toolCallId:s content:s", id, "tool", chaine(a, "id"), "arrêté avant la fin, résultat inconnu"));
    }
    while ((n = cJSON_DetachItemFromArray(nouveaux, 0)))
        cJSON_AddItemToArray(f->messages, n);
    cJSON_Delete(nouveaux);
    cJSON_Delete(f->attente);
    f->attente = cJSON_CreateArray();
}
