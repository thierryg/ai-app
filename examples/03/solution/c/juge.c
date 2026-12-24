/* Juge de déploiement : promouvoir, attendre ou revenir, d'après des mesures lues sur l'entrée standard. */
#include <cjson/cJSON.h>
#include <math.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

enum { PROMOUVOIR = 0, REVENIR = 1, INVALIDE = 2, ATTENDRE = 3 };

typedef __int128 large; /* Un produit de trois mesures peut dépasser 64 bits : ce type a deux fois la place. */

struct mesure {
    int64_t requetes, echecs, p95;
};

struct regles {
    int64_t requetes_min, erreurs_max, lenteur_max;
};

/* cJSON range tout nombre dans un double : au-delà de 2^53, un entier n'y est plus exact. On le refuse. */
static bool entier(const cJSON *objet, const char *champ, int64_t minimum, int64_t *valeur)
{
    const cJSON *n = cJSON_GetObjectItemCaseSensitive(objet, champ);
    if (!cJSON_IsNumber(n) || n->valuedouble != floor(n->valuedouble) || fabs(n->valuedouble) > 9007199254740992.0)
        return false;
    *valeur = (int64_t)n->valuedouble;
    return *valeur >= minimum;
}

static bool lire_mesure(const cJSON *objet, struct mesure *m)
{
    return entier(objet, "requetes", 0, &m->requetes) && entier(objet, "echecs", 0, &m->echecs)
        && entier(objet, "p95_ms", 0, &m->p95) && m->echecs <= m->requetes;
}

static bool lire(const char *texte, struct regles *r, struct mesure *en_place, struct mesure *candidate)
{
    cJSON *racine = cJSON_ParseWithOpts(texte, NULL, true); /* true : rien ne doit suivre l'objet. */
    const cJSON *regles = cJSON_GetObjectItemCaseSensitive(racine, "regles");
    bool valide = entier(regles, "requetes_min", 1, &r->requetes_min) && entier(regles, "erreurs_max_pour_mille", 0, &r->erreurs_max)
        && entier(regles, "lenteur_max_pour_cent", 100, &r->lenteur_max)
        && lire_mesure(cJSON_GetObjectItemCaseSensitive(racine, "en_place"), en_place)
        && lire_mesure(cJSON_GetObjectItemCaseSensitive(racine, "candidate"), candidate);
    cJSON_Delete(racine);
    return valide;
}

static int juger(const struct regles *r, const struct mesure *en_place, const struct mesure *candidate, const char **raison)
{
    int64_t base = candidate->requetes > r->requetes_min ? candidate->requetes : r->requetes_min;
    /* Ces échecs suffisent déjà à dépasser la limite, même si toutes les requêtes suivantes réussissent. */
    if ((large)candidate->echecs * 1000 > (large)r->erreurs_max * base)
        return *raison = "erreurs", REVENIR;
    if (candidate->requetes < r->requetes_min)
        return *raison = "echantillon", ATTENDRE;
    if (en_place->requetes < r->requetes_min)
        return *raison = "reference", ATTENDRE;
    if ((large)candidate->p95 * 100 > (large)r->lenteur_max * en_place->p95)
        return *raison = "lenteur", REVENIR;
    return *raison = "sain", PROMOUVOIR;
}

int main(void)
{
    static const char *const DECISIONS[] = {[PROMOUVOIR] = "promouvoir", [REVENIR] = "revenir", [ATTENDRE] = "attendre"};
    static char texte[1 << 16]; /* Des mesures tiennent en quelques lignes. Une entrée plus longue est tronquée, donc invalide. */
    size_t longueur = fread(texte, 1, sizeof texte - 1, stdin);
    texte[longueur] = '\0';

    struct regles regles;
    struct mesure en_place, candidate;
    if (!lire(texte, &regles, &en_place, &candidate)) {
        fputs("mesures invalides : champ absent, hors limites ou incohérent\n", stderr);
        return INVALIDE;
    }
    const char *raison;
    int decision = juger(&regles, &en_place, &candidate, &raison);
    printf("{\"decision\": \"%s\", \"raison\": \"%s\"}\n", DECISIONS[decision], raison);
    return decision;
}
