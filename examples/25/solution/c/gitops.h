#ifndef GITOPS_H
#define GITOPS_H
#include <cjson/cJSON.h>
#include <stdbool.h>
#include <stddef.h>

#define ETIQUETTE "cursus/application"
#define EMPREINTE "cursus/empreinte"
#define GARDER "cursus/garder"

enum { SORTES = 3, DEPLOYMENT = 2, INJOIGNABLE = -1 };
struct sorte { const char *nom, *version, *groupe, *pluriel; };
extern const struct sorte sortes[SORTES]; /* Dans l'ordre où on les applique. */

/* ---- cluster.c. Chaque appel rend le code HTTP, ou INJOIGNABLE. « *rendu » est à libérer, et NULL s'il n'y a rien. */
void cluster_ouvrir(const char *base, const char *espace);
void cluster_fermer(void);
const char *cluster_espace(void);
const char *cluster_panne(void);
int lire(int sorte, const char *nom, cJSON **rendu);
int les_notres(int sorte, const char *application, cJSON **rendu); /* Un tableau trié par nom. */
int appliquer(int sorte, const cJSON *objet, cJSON **rendu);
int supprimer(int sorte, const cJSON *objet);
static inline bool refus(int code) { return code >= 300; } /* 404 est rendu comme 200, avec NULL, sauf pour une écriture. */

/* ---- dossier.c */
struct voulu { int sorte; const char *nom; cJSON *objet; };
struct voulus { struct voulu *v; size_t n; };
/* Faux : « raison » dit pourquoi, et rien n'est à libérer. */
bool dossier_lire(const char *dossier, const char *espace, const char *application, struct voulus *lus, char *raison, size_t taille);
void dossier_liberer(struct voulus *lus);

/* Descendre dans metadata : une clé absente, ou d'un autre type, donne "". */
const cJSON *champ(const cJSON *objet, const char *cle);
const char *meta(const cJSON *objet, const char *genre, const char *cle);
#endif
