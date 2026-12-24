/* Un très petit moteur de workflows durables. Il fait à la vue de tous ce qu'un SDK fait sans le dire : relire et rejouer.
 *
 * Le principe tient en trois phrases. À chaque réveil, le serveur envoie toute l'histoire, et la fonction repart du début.
 * Ce que l'histoire contient déjà est rendu aussitôt. Au premier résultat manquant, on s'arrête, et on envoie les demandes nouvelles. */
#ifndef MOTEUR_H
#define MOTEUR_H

#include "proto.h"

#include <cjson/cJSON.h>

/* ---- Outils JSON ---- */

cJSON *champ(const cJSON *objet, const char *nom); /* NULL si absent, ou si ce n'est pas un objet. */
const char *chaine(const cJSON *objet, const char *nom); /* "" si absent. */
/* Construit un objet. Format : « nom:type nom:type ». s chaîne, i entier, b booléen, j JSON donné, c JSON copié. NULL donne null. */
cJSON *objet(const char *format, ...);

/* ---- Ce que voit un workflow ---- */

/* Comment un appel se termine. Tout sauf FAIT arrête la fonction en cours : elle rend ce code à son appelant. */
enum issue {
    FAIT,
    SUSPENDU, /* Il manque un résultat. Ce n'est pas une erreur : on reviendra. */
    ECHEC,    /* Une activité a renoncé. La raison est dans contexte.raison. */
    DIVERGENCE /* Le code ne correspond plus à l'histoire. */
};

struct contexte {
    const char *file, *etape;
    char raison[512];
    struct evenement *histoire;
    int nombre, rang; /* rang : combien de demandes le code a faites. */
    struct texte ordres; /* Les demandes nouvelles, déjà écrites au format du serveur. */
    int nouvelles;
    cJSON *corbeille; /* Tout ce que le workflow reçoit ou confie. Vidée d'un coup à la fin, où que l'on s'arrête. */
};

struct reprise { long long delai_ms; int essais; long long attente_max_ms; };

const char *ident_workflow(const struct contexte *x);
const cJSON *entree_workflow(struct contexte *x);
cJSON *confier(struct contexte *x, cJSON *o); /* Le moteur libérera cet objet. */
/* Prend possession de l'entrée. Le résultat appartient au moteur. */
enum issue activite(struct contexte *x, const char *type, cJSON *entree, struct reprise r, const cJSON **resultat);
/* Attend un message, avec une limite de temps. Rend un message NULL si le délai passe avant. */
enum issue attendre(struct contexte *x, const char *message, long long limite_ms, const cJSON **recu);
/* Vrai pour une exécution qui arrive ici pour la première fois. Faux si elle est déjà passée, avec l'ancien code. */
bool rustine(struct contexte *x, const char *nom);

typedef enum issue workflow(struct contexte *x, cJSON **resultat);

/* Vérifie qu'un code sait relire une histoire enregistrée par « temporal workflow show --output json ». */
bool rejouer(const char *fichier, workflow *w);

/* ---- L'ouvrier ---- */

struct echec { char raison[256]; bool definitif; };
/* Rend le résultat, ou NULL en remplissant l'échec. */
typedef cJSON *action(const cJSON *entree, struct echec *e);

struct activite_connue { const char *nom; action *faire; };

struct ouvrier {
    const char *adresse, *file, *type;
    workflow *workflow;
    const struct activite_connue *actions; /* Se termine par un nom NULL. */
};
void tourner(const struct ouvrier *o, bool decisions); /* Demande du travail, sans fin. */

#endif
