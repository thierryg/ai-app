/* Un serveur HTTP/1.1 minimal : un fil par connexion, une demande par connexion. En production, placez-le derrière un vrai serveur. */
#ifndef HTTP_H
#define HTTP_H

#include <stdbool.h>
#include <stddef.h>

struct requete {
    char methode[8], chemin[1024];
    char *entetes; /* « nom: valeur », une ligne chacun. */
    char *corps;   /* NULL si le corps est absent, trop grand ou sans longueur annoncée. */
    size_t longueur;
    int prise;
};

/* La valeur d'un en-tête, à libérer, ou NULL. La casse du nom ne compte pas. */
char *entete(const struct requete *r, const char *nom);

/* Envoie tout, ou rend faux : le client est parti. */
bool envoyer(int prise, const void *octets, size_t longueur);

/* « entetes » : des lignes complètes, terminées par \r\n, ou "". Rend faux si le client est parti. */
bool repondre(const struct requete *r, int code, const char *type, const char *entetes, const void *corps, size_t longueur);

/* Commence une réponse dont on ne connaît pas la taille : la fermeture de la connexion en marquera la fin. */
bool commencer_flux(const struct requete *r, const char *entetes);

/* Ne rend la main qu'en cas d'échec au démarrage. « pret » est appelée une fois, quand le port est ouvert. */
void servir(const char *hote, int port, size_t corps_max, void (*pret)(int port), void (*traiter)(struct requete *));

#endif
