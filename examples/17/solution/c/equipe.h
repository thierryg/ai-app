/* Ce que le spécialiste et le superviseur partagent. */
#ifndef EQUIPE_H
#define EQUIPE_H

#include <cjson/cJSON.h>
#include <stdatomic.h>
#include <stdbool.h>
#include <stddef.h>

#define VERSION "1.0"
enum { OCTETS_MAX = 1 << 20, UUID = 37 };

const char *reglage(const char *nom, const char *defaut);
cJSON *json_env(const char *nom);      /* Une variable qui contient du JSON. Arrête le programme si elle est illisible. */
const cJSON *consignes(void);
void identifiant(char sortie[UUID]);

/* Des lectures qui supportent NULL et les mauvais types. */
cJSON *champ(const cJSON *objet, const char *nom);
const char *chaine(const cJSON *objet, const char *nom); /* "" si absent. */

/* Un texte qui grandit. À libérer avec free(t.texte). */
struct texte { char *texte; size_t longueur; };
void ajouter(struct texte *t, const char *format, ...) __attribute__((format(printf, 2, 3)));

/* Rend le code HTTP et l'objet reçu, à libérer ; 0 et NULL en cas de panne. « arret » peut couper l'appel depuis un autre fil. */
long appeler_http(const char *url, const cJSON *corps, const char *const entetes[2], long secondes, atomic_bool *arret, cJSON **recu);

/* Interroge le modèle. Avec un schéma, la réponse est déjà lue comme du JSON. Rend NULL en cas d'échec, et la raison. */
cJSON *modele(const char *consigne, const char *texte, const cJSON *schema, atomic_bool *arret, long long *jetons, const char **raison);

int agent(int port);
int superviseur(void);

#endif
