/* Ce que l'on veut. Tout est lu et vérifié avant le premier geste. Un seul fichier faux, et rien ne bouge. */
#define _GNU_SOURCE
#include "gitops.h"

#include <dirent.h>
#include <errno.h>
#include <openssl/sha.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static int json_visible(const struct dirent *e)
{
    size_t n = strlen(e->d_name);
    return n > 5 && *e->d_name != '.' && !strcmp(e->d_name + n - 5, ".json");
}

static int par_octets(const struct dirent **a, const struct dirent **b)
{
    return strcmp((*a)->d_name, (*b)->d_name); /* alphasort suivrait la langue du poste. */
}

static char *contenu(const char *dossier, const char *fichier, size_t *taille)
{
    char *chemin = NULL, *octets = NULL;
    size_t place = 0;
    if (asprintf(&chemin, "%s/%s", dossier, fichier) < 0)
        abort();
    FILE *f = fopen(chemin, "rb"), *vers = open_memstream(&octets, &place);
    free(chemin);
    if (!vers)
        abort();
    bool juste = f;
    char bloc[4096];
    for (size_t n; f && (n = fread(bloc, 1, sizeof bloc, f)) > 0;)
        fwrite(bloc, 1, n, vers);
    if (f) {
        juste = !ferror(f);
        fclose(f);
    }
    fclose(vers); /* Ajoute un zéro final, qui n'est pas compté. */
    *taille = place;
    if (juste)
        return octets;
    free(octets);
    return NULL;
}

static bool nom_permis(const char *nom)
{
    size_t n = strlen(nom);
    return n && n <= 63 && *nom != '-' && nom[n - 1] != '-' && strspn(nom, "abcdefghijklmnopqrstuvwxyz0123456789-") == n;
}

static bool annoter(cJSON *m, const char *genre, const char *cle, const char *valeur)
{
    cJSON *notes = cJSON_GetObjectItemCaseSensitive(m, genre);
    if (!notes)
        notes = cJSON_AddObjectToObject(m, genre);
    if (!cJSON_IsObject(notes))
        return false;
    cJSON_DeleteItemFromObjectCaseSensitive(notes, cle);
    return cJSON_AddStringToObject(notes, cle, valeur);
}

static bool est(const cJSON *objet, const char *cle, const char *attendu)
{
    const char *t = cJSON_GetStringValue(champ(objet, cle));
    return t && !strcmp(t, attendu);
}

static bool lire_objet(const char *octets, size_t taille, const char *espace, const char *application, struct voulu *v)
{
    unsigned char somme[SHA256_DIGEST_LENGTH];
    char empreinte[2 * sizeof somme + 1];
    SHA256((const unsigned char *)octets, taille, somme);
    for (size_t i = 0; i < sizeof somme; i++)
        sprintf(empreinte + 2 * i, "%02x", somme[i]);

    v->objet = cJSON_ParseWithOpts(octets, NULL, true); /* Vrai : rien ne doit suivre l'objet. */
    v->nom = meta(v->objet, NULL, "name");
    for (v->sorte = 0; v->sorte < SORTES; v->sorte++)
        if (est(v->objet, "kind", sortes[v->sorte].nom) && est(v->objet, "apiVersion", sortes[v->sorte].version))
            break;
    cJSON *m = (cJSON *)champ(v->objet, "metadata");
    if (v->sorte < SORTES && nom_permis(v->nom) && (!champ(m, "namespace") || est(m, "namespace", espace)) && annoter(m, "labels", ETIQUETTE, application)
        && annoter(m, "annotations", EMPREINTE, empreinte))
        return true;
    cJSON_Delete(v->objet);
    return false;
}

static int par_ordre(const void *a, const void *b)
{
    const struct voulu *x = a, *y = b;
    return x->sorte != y->sorte ? x->sorte - y->sorte : strcmp(x->nom, y->nom);
}

bool dossier_lire(const char *dossier, const char *espace, const char *application, struct voulus *lus, char *raison, size_t taille)
{
    struct dirent **fichiers = NULL;
    int n = scandir(dossier, &fichiers, json_visible, par_octets);
    if (n < 0) {
        snprintf(raison, taille, "%s", strerror(errno));
        return false;
    }
    bool juste = true;
    *lus = (struct voulus){calloc((size_t)n + 1, sizeof *lus->v), 0};
    if (!lus->v)
        abort();
    for (int i = 0; i < n; i++) {
        const char *fichier = fichiers[i]->d_name;
        size_t long_ = 0;
        char *octets = juste ? contenu(dossier, fichier, &long_) : NULL;
        struct voulu *v = &lus->v[lus->n];
        if (juste && !(octets && lire_objet(octets, long_, espace, application, v))) {
            snprintf(raison, taille, "%s : objet refusé", fichier);
            juste = false;
        } else if (juste) {
            lus->n++;
            for (size_t j = 0; j + 1 < lus->n; j++)
                if (!par_ordre(&lus->v[j], v)) {
                    snprintf(raison, taille, "%s : %s/%s est décrit deux fois", fichier, sortes[v->sorte].nom, v->nom);
                    juste = false;
                }
        }
        free(octets);
        free(fichiers[i]);
    }
    free(fichiers);
    if (juste && !lus->n) { /* Une copie ratée ressemble à « on ne veut plus rien ». */
        snprintf(raison, taille, "dossier vide : je ne supprime pas tout");
        juste = false;
    }
    if (juste)
        qsort(lus->v, lus->n, sizeof *lus->v, par_ordre);
    else
        dossier_liberer(lus);
    return juste;
}

void dossier_liberer(struct voulus *lus)
{
    for (size_t i = 0; i < lus->n; i++)
        cJSON_Delete(lus->v[i].objet); /* « nom » pointe dedans : il part avec. */
    free(lus->v);
    *lus = (struct voulus){0};
}
