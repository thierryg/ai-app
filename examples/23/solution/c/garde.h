#ifndef GARDE_H
#define GARDE_H

#include <cjson/cJSON.h>
#include <stdbool.h>
#include <stddef.h>

/* Un texte qui grandit. */
struct tampon { char *t; size_t n, place; };
void ajouter(struct tampon *b, const char *octets, size_t n);

/* « nom » exactement : cJSON_GetObjectItem, lui, ignore la casse. */
cJSON *champ(const cJSON *objet, const char *nom);
const char *chaine(const cJSON *objet, const char *nom); /* "" si le champ manque ou n'est pas un texte. */
bool vrai(const cJSON *objet, const char *nom);
bool contient(const cJSON *liste, const char *texte);

/* journal.c : chaque ligne scelle la précédente. */
void hexa(const unsigned char *octets, size_t n, char *sortie); /* « sortie » : 2n + 1 octets. */
void resume(const char *texte, size_t n, char sortie[65]);
bool journal_ouvrir(const char *chemin);
/* Prend possession de l'événement. Faux si la ligne n'est pas entière : l'appelant n'agit alors pas. */
bool journal_ecrire(cJSON *evenement);

/* filtre.c : ce qui ne doit pas sortir. */
void filtre_preparer(const cJSON *hotes, const char *const *secrets, size_t n);
char *masquer(const char *texte);     /* À libérer. */
cJSON *masquer_tout(const cJSON *x);  /* Une copie, à libérer. */
char *nettoyer(const char *texte);    /* À libérer. */

#endif
