/* Ce que partagent les quatre morceaux de la console : outils JSON, monde, conversation, agent. */
#ifndef CONSOLE_H
#define CONSOLE_H

#include "http.h"

#include <cjson/cJSON.h>
#include <pthread.h>
#include <stdatomic.h>
#include <stdbool.h>
#include <stddef.h>

enum { IDENT = 33, EMPREINTE = 65, DATE = 40, TOURS_MAX = 8, CORPS_MAX = 200000, OUVERTS_MAX = 8 };

/* Pourquoi une demande ou une exécution s'arrête. PANNE : la raison est pour le journal du serveur, pas pour la page. */
struct arret {
    enum { RIEN, REFUS, PANNE, ANNULE } genre;
    int code;
    char raison[400];
};
/* Remplit l'arrêt et rend faux, pour s'écrire en une ligne. */
bool refuser(struct arret *a, int code, const char *format, ...) __attribute__((format(printf, 3, 4)));
bool tomber(struct arret *a, const char *format, ...) __attribute__((format(printf, 2, 3)));

/* ---- commun.c ---- */

const char *reglage(const char *nom, const char *defaut);
cJSON *champ(const cJSON *objet, const char *nom); /* NULL si absent, ou si ce n'est pas un objet. */
const char *chaine(const cJSON *objet, const char *nom); /* "" si absent. */
/* Construit un objet. Format : « nom:type nom:type ». s chaîne, i long long, b booléen, j JSON donné, c JSON copié. NULL donne null. */
cJSON *objet(const char *format, ...);
cJSON *liste(cJSON *seul);
char *canon(const cJSON *o); /* Clés triées, sans espace : deux objets égaux donnent le même texte. À libérer. */
void empreinte(const char *texte, char sortie[EMPREINTE]);
void identifiant(char sortie[IDENT]);
long long maintenant(void); /* Millisecondes. */
void iso(long long ms, char sortie[DATE]);

struct texte { char *texte; size_t longueur; };
void ajouter(struct texte *t, const char *octets, size_t n);

/* Un appel HTTP. « recevoir » voit passer chaque morceau et peut tout arrêter en rendant faux. Rend le code, ou 0. */
struct appel {
    const char *url, *entete;
    const cJSON *corps;
    long secondes; /* Le temps total, ou le silence toléré pour un flux. */
    bool flux;
    atomic_bool *stop;
    bool (*recevoir)(void *contexte, const char *octets, size_t n);
    void *contexte;
};
long appeler(const struct appel *a);

/* ---- monde.c ---- */

bool connaitre_monde(const char *base);
const cJSON *outils(void);
int effet(const char *outil); /* 1 : il agit. 0 : il lit. -1 : il n'existe pas. */
long poster(const char *chemin, const cJSON *corps, const char *cle, cJSON **recu); /* 0 : aucune réponse. */
/* Ce qui va se passer, et l'empreinte de ce que la personne aura sous les yeux. */
bool apercu(const char *outil, const cJSON *arguments, cJSON **vu, char marque[EMPREINTE], struct arret *e);
void ouvrir_registre(const char *dossier);
const char *chemin_registre(void);
bool noter(cJSON *faits, struct arret *e); /* Prend possession des faits. */

/* ---- fil.c ---- */

/* Les événements d'une exécution. On y ajoute, on n'y change rien : chaque lecteur avance à son rythme. */
struct execution {
    pthread_mutex_t verrou;
    pthread_cond_t change;
    char **lignes;
    int nombre, tenue; /* « tenue » : combien la regardent. Le dernier qui part la libère. */
    bool finie;
};

struct fil {
    struct fil *suivant;
    char ident[65], fichier[1024];
    pthread_mutex_t verrou; /* Protège ce qui suit entre deux demandes. Pendant une exécution, elle seule touche aux messages et à l'état. */
    bool actif;
    atomic_bool stop;
    struct execution *execution;
    cJSON *attente, *messages, *etat;
    char *reprise; /* Les dernières décisions reçues, pour reconnaître un double envoi. */
    const char *par;
    long long entree, sortie;
    struct { const char *fin; cJSON *champs; } ouverts[OUVERTS_MAX];
    int nombre_ouverts;
};

struct fil *trouver_fil(const char *ident, bool creer, struct arret *e);
bool identifiant_correct(const char *texte);
struct execution *nouvelle_execution(void);
void lacher(struct execution *x);
void diffuser(struct fil *f, const struct requete *r);
void ranger(struct fil *f);
bool annuler(struct fil *f, struct arret *e);

void emettre(struct fil *f, const char *genre, cJSON *champs); /* Prend possession des champs. */
void ouvrir(struct fil *f, const char *debut, const char *fin, cJSON *champs);
bool fermer(struct fil *f);
void modifier(struct fil *f, const char *cle, bool ajout, cJSON *valeur);
void rendre(struct fil *f, const char *appel, cJSON *contenu); /* Prend possession du contenu. */
void solder(struct fil *f);

/* ---- agent.c ---- */

void regler_agent(void);
/* Vérifie tout, puis lance l'exécution. Rend le fil à suivre, ou NULL. */
struct fil *demander(const cJSON *entree, const cJSON *qui, struct arret *e);
bool exiger(const cJSON *qui, const char *droit, struct arret *e);

#endif
