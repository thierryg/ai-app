/* Le strict nécessaire pour parler au serveur Temporal : le format Protocol Buffers, et un appel gRPC par curl.
 * Temporal ne fournit aucun SDK pour C. Les numéros de champs viennent de ses fichiers .proto publics. */
#ifndef PROTO_H
#define PROTO_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

/* Une suite d'octets qui grandit. Le zéro final n'est pas compté. Se libère avec free(t.o). */
struct texte { char *o; size_t n; };
void ajouter(struct texte *t, const void *octets, size_t n);
struct texte texte_format(const char *format, ...) __attribute__((format(printf, 1, 2)));

/* Écrire un message : une suite de « numéro du champ, valeur ». Un message contenu s'écrit comme un texte. */
void ecrire_nombre(struct texte *m, int champ, uint64_t v);
void ecrire_texte(struct texte *m, int champ, const char *v);
void ecrire_message(struct texte *m, int champ, struct texte contenu); /* Prend possession du contenu. */
struct texte ecrire_duree(long long ms);
struct texte ecrire_json(const char *json); /* Des octets, avec l'étiquette « json/plain ». */

/* Lire un message sans le copier : une vue est un morceau du tampon reçu. */
struct vue { const char *o; size_t n; };
/* Avance d'un champ. Faux à la fin, ou si le message est abîmé : « reste » n'est alors pas vide. */
bool champ_suivant(struct vue *reste, int *champ, uint64_t *nombre, struct vue *valeur);
struct vue lire_vue(struct vue m, int champ); /* Vide si absent. */
uint64_t lire_nombre(struct vue m, int champ);
char *copier(struct vue v); /* À libérer. */

/* Une connexion au serveur, avec son poste HTTP/2. Chaque fil a la sienne. */
struct canal { void *curl; const char *adresse; };
/* Prend possession de la demande. Écrit la raison d'un échec sur la sortie d'erreur. */
bool appeler_serveur(struct canal *c, const char *methode, struct texte demande, struct texte *reponse);

#endif
