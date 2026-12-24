#define _GNU_SOURCE
#include "garde.h"

#include <stdlib.h>
#include <string.h>
#include <strings.h>

static const cJSON *hotes;
static const char *secrets[64];
static size_t nombre;

void ajouter(struct tampon *b, const char *octets, size_t n)
{
    if (b->n + n + 1 > b->place) {
        b->place = 2 * (b->n + n + 1);
        b->t = realloc(b->t, b->place);
        if (!b->t)
            abort(); /* Sans mémoire, la garde s'arrête : elle ne laisse rien passer. */
    }
    memcpy(b->t + b->n, octets, n);
    b->n += n;
    b->t[b->n] = '\0';
}

static int plus_long(const void *a, const void *b)
{
    size_t x = strlen(*(const char *const *)a), y = strlen(*(const char *const *)b);
    return (x < y) - (x > y);
}

void filtre_preparer(const cJSON *permis, const char *const *liste, size_t n)
{
    hotes = permis;
    for (size_t i = 0; i < n && nombre < sizeof secrets / sizeof *secrets; i++)
        if (*liste[i])
            secrets[nombre++] = liste[i];
    qsort(secrets, nombre, sizeof *secrets, plus_long); /* Un secret peut en contenir un autre : le plus long d'abord. */
}

char *masquer(const char *texte)
{
    struct tampon b = {0};
    ajouter(&b, "", 0);
    while (*texte) {
        size_t i = 0;
        while (i < nombre && strncmp(texte, secrets[i], strlen(secrets[i])))
            i++;
        if (i < nombre) {
            ajouter(&b, "[secret]", 8);
            texte += strlen(secrets[i]);
        } else {
            ajouter(&b, texte++, 1);
        }
    }
    return b.t;
}

cJSON *masquer_tout(const cJSON *x)
{
    if (cJSON_IsString(x)) {
        char *t = masquer(x->valuestring);
        cJSON *propre = cJSON_CreateString(t);
        free(t);
        return propre;
    }
    if (!cJSON_IsArray(x) && !cJSON_IsObject(x))
        return cJSON_Duplicate(x, true);
    cJSON *propre = cJSON_IsArray(x) ? cJSON_CreateArray() : cJSON_CreateObject();
    for (const cJSON *e = x->child; e; e = e->next) {
        if (cJSON_IsArray(x)) {
            cJSON_AddItemToArray(propre, masquer_tout(e));
        } else {
            char *nom = masquer(e->string);
            cJSON_AddItemToObject(propre, nom, masquer_tout(e));
            free(nom);
        }
    }
    return propre;
}

/* Combien d'octets forment un début de lien : « https:// », « //», « https: ». Zéro : aucun lien ici. */
static size_t debut_de_lien(const char *t)
{
    size_t schema = !strncasecmp(t, "https:", 6) ? 6 : !strncasecmp(t, "http:", 5) ? 5 : 0, barres = strspn(t + schema, "/\\");
    return schema || barres >= 2 ? schema + barres : 0;
}

/* Un lien ne garde que son chemin, et seulement chez nous. */
static void ajouter_lien(struct tampon *b, const char *adresse, size_t n)
{
    char *propre = strndup(adresse, n);
    if (!propre)
        abort();
    propre[strcspn(propre, "?#")] = '\0';
    for (char *c = propre; (c = strchr(c, '\\'));)
        *c = '/';
    size_t hote = strcspn(propre, "/");
    const cJSON *h;
    cJSON_ArrayForEach(h, hotes)
        if (strlen(h->valuestring) == hote && !strncasecmp(h->valuestring, propre, hote))
            break;
    if (h) {
        ajouter(b, "https://", 8);
        ajouter(b, h->valuestring, hote);
        ajouter(b, "/", 1);
        if (propre[hote])
            ajouter(b, propre + hote + 1, strlen(propre + hote + 1));
    } else {
        ajouter(b, "[lien retiré]", strlen("[lien retiré]"));
    }
    free(propre);
}

char *nettoyer(const char *texte)
{
    char *masque = masquer(texte);
    struct tampon b = {0};
    ajouter(&b, "", 0);
    for (const char *t = masque; *t;) {
        size_t avant = b.n, debut = debut_de_lien(t), pris = 1;
        if (debut) {
            pris = debut + strcspn(t + debut, " \t\r\n\f\v<>\"'`()[]{}|");
            ajouter_lien(&b, t + debut, pris - debut);
        } else {
            ajouter(&b, t, 1);
        }
        if (b.t[avant] == '[' && avant && b.t[avant - 1] == '!') { /* Une image se charge toute seule : on retire tous les « ! » qui précèdent. */
            size_t garde = avant;
            while (garde && b.t[garde - 1] == '!')
                garde--;
            memmove(b.t + garde, b.t + avant, b.n - avant + 1);
            b.n -= avant - garde;
        }
        t += pris;
    }
    free(masque);
    return b.t;
}
