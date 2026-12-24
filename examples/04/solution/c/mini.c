/* Tokeniseur BPE, tête d'attention et échantillonneur, sans bibliothèque de calcul. */
#include <cjson/cJSON.h>
#include <math.h>
#include <stdbool.h>
#include <stddef.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static _Noreturn void refuser(const char *raison)
{
    fprintf(stderr, "entrée invalide : %s\n", raison);
    exit(1);
}

/* Une réserve : tout ce qui est alloué est chaîné, puis libéré d'un coup à la fin. Le programme ne traite qu'une demande. */
struct bloc {
    struct bloc *suivant;
    max_align_t donnees[];
};
static struct bloc *reserve;

static void *allouer(size_t nombre, size_t taille)
{
    struct bloc *b = nombre > (1u << 28) / taille ? NULL : calloc(1, sizeof *b + nombre * taille);
    if (!b)
        refuser("mémoire insuffisante");
    b->suivant = reserve;
    reserve = b;
    return b->donnees;
}

static void vider(void)
{
    for (struct bloc *b = reserve, *suivant; b; b = suivant) {
        suivant = b->suivant;
        free(b);
    }
}

struct entiers { size_t *v, n; };
struct paire { size_t a, b; };
struct fusions { struct paire *v; size_t n; };
struct matrice { double *v; size_t lignes, colonnes; };

/* Lecture du JSON */

static const cJSON *champ(const cJSON *d, const char *nom)
{
    const cJSON *c = cJSON_GetObjectItemCaseSensitive(d, nom);
    if (!c)
        refuser(nom);
    return c;
}

static double nombre(const cJSON *n)
{
    if (!cJSON_IsNumber(n))
        refuser("nombre attendu");
    return n->valuedouble;
}

static size_t indice(const cJSON *n)
{
    double x = nombre(n);
    if (x < 0 || x > 1e9 || x != floor(x))
        refuser("entier positif attendu");
    return (size_t)x;
}

static struct entiers lire_entiers(const cJSON *liste)
{
    if (!cJSON_IsArray(liste))
        refuser("liste attendue");
    struct entiers e = {allouer((size_t)cJSON_GetArraySize(liste) + 1, sizeof *e.v), 0};
    const cJSON *n;
    cJSON_ArrayForEach(n, liste) e.v[e.n++] = indice(n);
    return e;
}

static struct fusions lire_fusions(const cJSON *liste)
{
    struct fusions f = {allouer((size_t)cJSON_GetArraySize(liste) + 1, sizeof *f.v), 0};
    const cJSON *paire;
    cJSON_ArrayForEach(paire, liste) {
        struct entiers e = lire_entiers(paire);
        if (e.n != 2 || e.v[0] >= 256 + f.n || e.v[1] >= 256 + f.n)
            refuser("fusion"); /* Une fusion ne peut citer que des jetons déjà connus. */
        f.v[f.n++] = (struct paire){e.v[0], e.v[1]};
    }
    return f;
}

static struct matrice lire_matrice(const cJSON *liste)
{
    int lignes = cJSON_GetArraySize(liste), colonnes = cJSON_GetArraySize(cJSON_GetArrayItem(liste, 0));
    if (lignes < 1 || colonnes < 1)
        refuser("matrice vide");
    struct matrice m = {allouer((size_t)lignes * (size_t)colonnes, sizeof *m.v), (size_t)lignes, (size_t)colonnes};
    const cJSON *ligne, *n;
    double *p = m.v;
    cJSON_ArrayForEach(ligne, liste) {
        if (cJSON_GetArraySize(ligne) != colonnes)
            refuser("dimensions incompatibles");
        cJSON_ArrayForEach(n, ligne) *p++ = nombre(n);
    }
    return m;
}

/* Tokeniseur */

static struct entiers octets(const char *texte)
{
    size_t n = strlen(texte);
    struct entiers e = {allouer(n + 1, sizeof *e.v), n};
    for (size_t i = 0; i < n; i++)
        e.v[i] = (unsigned char)texte[i]; /* char est souvent signé : sans cette conversion, « é » serait négatif. */
    return e;
}

/* Sur place : on écrit toujours derrière ce que l'on lit. */
static void fusionner(struct entiers *ids, struct paire p, size_t nouveau)
{
    size_t ecrit = 0;
    for (size_t i = 0; i < ids->n;) {
        if (i + 1 < ids->n && ids->v[i] == p.a && ids->v[i + 1] == p.b) {
            ids->v[ecrit++] = nouveau;
            i += 2;
        } else {
            ids->v[ecrit++] = ids->v[i++];
        }
    }
    ids->n = ecrit;
}

static int comparer(const void *x, const void *y)
{
    const struct paire *p = x, *q = y;
    return p->a != q->a ? (p->a > q->a) - (p->a < q->a) : (p->b > q->b) - (p->b < q->b);
}

/* Le C n'a pas de dictionnaire. On trie les paires : les identiques se suivent, il reste à mesurer les séries. */
static size_t plus_frequente(const struct entiers *ids, struct paire *tri, struct paire *meilleure)
{
    size_t n = ids->n > 1 ? ids->n - 1 : 0, record = 0;
    for (size_t i = 0; i < n; i++)
        tri[i] = (struct paire){ids->v[i], ids->v[i + 1]};
    qsort(tri, n, sizeof *tri, comparer);
    for (size_t debut = 0, i = 1; i <= n; i++) {
        if (i < n && !comparer(&tri[i], &tri[debut]))
            continue;
        if (i - debut > record) { /* Strictement : à égalité, la plus petite paire, vue la première, est gardée. */
            record = i - debut;
            *meilleure = tri[debut];
        }
        debut = i;
    }
    return record;
}

static struct fusions entrainer(const char *texte, size_t nombre_max)
{
    struct entiers ids = octets(texte);
    struct paire *tri = allouer(ids.n + 1, sizeof *tri), p;
    struct fusions f = {allouer(nombre_max + 1, sizeof *f.v), 0};
    while (f.n < nombre_max && plus_frequente(&ids, tri, &p) >= 2) {
        fusionner(&ids, p, 256 + f.n);
        f.v[f.n++] = p;
    }
    return f;
}

static void ecrire_octets(size_t jeton, const struct fusions *f, cJSON *sortie)
{
    if (jeton >= 256 + f->n)
        refuser("jeton inconnu");
    if (jeton < 256) {
        cJSON_AddItemToArray(sortie, cJSON_CreateNumber((double)jeton));
        return;
    }
    ecrire_octets(f->v[jeton - 256].a, f, sortie);
    ecrire_octets(f->v[jeton - 256].b, f, sortie);
}

/* Calcul */

static void softmax(double *x, size_t n)
{
    double haut = -INFINITY, somme = 0;
    for (size_t i = 0; i < n; i++)
        haut = fmax(haut, x[i]);
    for (size_t i = 0; i < n; i++)
        somme += x[i] = exp(x[i] - haut); /* Sans cette soustraction, exp(1000) déborde. */
    for (size_t i = 0; i < n; i++)
        x[i] /= somme;
}

static struct matrice attention(struct matrice q, struct matrice k, struct matrice v, bool masque, struct matrice *poids)
{
    if (q.colonnes != k.colonnes || k.lignes != v.lignes)
        refuser("dimensions incompatibles");
    *poids = (struct matrice){allouer(q.lignes * k.lignes, sizeof(double)), q.lignes, k.lignes};
    struct matrice sortie = {allouer(q.lignes * v.colonnes, sizeof(double)), q.lignes, v.colonnes};
    for (size_t i = 0; i < q.lignes; i++) {
        double *rang = poids->v + i * k.lignes;
        for (size_t j = 0; j < k.lignes; j++) {
            for (size_t c = 0; c < k.colonnes; c++)
                rang[j] += q.v[i * q.colonnes + c] * k.v[j * k.colonnes + c];
            rang[j] = masque && j > i ? -INFINITY : rang[j] / sqrt((double)k.colonnes);
        }
        softmax(rang, k.lignes);
        for (size_t j = 0; j < v.lignes; j++)
            for (size_t c = 0; c < v.colonnes; c++)
                sortie.v[i * v.colonnes + c] += rang[j] * v.v[j * v.colonnes + c];
    }
    return sortie;
}

struct candidat { double score; size_t rang; };

static int par_score(const void *x, const void *y)
{
    const struct candidat *a = x, *b = y; /* qsort n'est pas stable : le rang départage les égalités. */
    return a->score != b->score ? (a->score < b->score) - (a->score > b->score) : (a->rang > b->rang) - (a->rang < b->rang);
}

static struct matrice distribution(struct matrice scores, double temperature, size_t top_k, double top_p)
{
    size_t n = scores.colonnes, candidats = n;
    struct candidat *ordre = allouer(n, sizeof *ordre);
    for (size_t i = 0; i < n; i++)
        ordre[i] = (struct candidat){scores.v[i], i};
    qsort(ordre, n, sizeof *ordre, par_score);
    if (temperature == 0) { /* Choix glouton : diviser par zéro n'a pas de sens. */
        candidats = 1;
        temperature = 1;
    }
    if (top_k && top_k < candidats)
        candidats = top_k;
    double *p = allouer(candidats, sizeof *p), total = 0;
    for (size_t i = 0; i < candidats; i++)
        p[i] = ordre[i].score / temperature;
    softmax(p, candidats);
    size_t garde = 0;
    while (garde < candidats && total < top_p) /* Le plus petit groupe qui atteint top_p. */
        total += p[garde++];
    struct matrice resultat = {allouer(n, sizeof(double)), 1, n};
    for (size_t i = 0; i < garde; i++)
        resultat.v[ordre[i].rang] = p[i] / total;
    return resultat;
}

static size_t tirer(struct matrice p, double hasard)
{
    double total = 0;
    for (size_t i = 0; i < p.colonnes; i++)
        if (hasard < (total += p.v[i]))
            return i;
    for (size_t i = p.colonnes; i-- > 0;) /* Les arrondis peuvent laisser un total de 0,9999. */
        if (p.v[i] > 0)
            return i;
    refuser("aucune probabilité positive");
}

/* Une ligne de nombres, comme une matrice d'une seule ligne. */
static struct matrice lire_ligne(const cJSON *liste)
{
    struct matrice m = {allouer((size_t)cJSON_GetArraySize(liste) + 1, sizeof *m.v), 1, 0};
    const cJSON *n;
    cJSON_ArrayForEach(n, liste) m.v[m.colonnes++] = nombre(n);
    if (!m.colonnes)
        refuser("liste vide");
    return m;
}

static cJSON *en_json(struct matrice m)
{
    cJSON *liste = cJSON_CreateArray();
    for (size_t i = 0; i < m.lignes; i++)
        cJSON_AddItemToArray(liste, cJSON_CreateDoubleArray(m.v + i * m.colonnes, (int)m.colonnes));
    return liste;
}

static void traiter(const cJSON *d, cJSON *r)
{
    const char *commande = cJSON_GetStringValue(champ(d, "commande")), *texte;
    if (!commande)
        refuser("commande");
    if (!strcmp(commande, "entrainer") || !strcmp(commande, "encoder")) {
        if (!(texte = cJSON_GetStringValue(champ(d, "texte"))))
            refuser("texte");
        bool apprend = !strcmp(commande, "entrainer");
        cJSON *liste = cJSON_AddArrayToObject(r, apprend ? "fusions" : "jetons");
        if (apprend) {
            struct fusions f = entrainer(texte, indice(champ(d, "nombre")));
            for (size_t i = 0; i < f.n; i++)
                cJSON_AddItemToArray(liste, cJSON_CreateIntArray((int[]){(int)f.v[i].a, (int)f.v[i].b}, 2));
        } else {
            struct fusions f = lire_fusions(champ(d, "fusions"));
            struct entiers ids = octets(texte);
            for (size_t i = 0; i < f.n; i++) /* Dans l'ordre de l'apprentissage. */
                fusionner(&ids, f.v[i], 256 + i);
            for (size_t i = 0; i < ids.n; i++)
                cJSON_AddItemToArray(liste, cJSON_CreateNumber((double)ids.v[i]));
        }
    } else if (!strcmp(commande, "decoder")) {
        struct fusions f = lire_fusions(champ(d, "fusions"));
        struct entiers jetons = lire_entiers(champ(d, "jetons"));
        cJSON *sortie = cJSON_AddArrayToObject(r, "octets");
        for (size_t i = 0; i < jetons.n; i++)
            ecrire_octets(jetons.v[i], &f, sortie);
    } else if (!strcmp(commande, "attention")) {
        struct matrice poids, sortie = attention(lire_matrice(champ(d, "q")), lire_matrice(champ(d, "k")), lire_matrice(champ(d, "v")),
                                                 cJSON_IsTrue(champ(d, "masque")), &poids);
        cJSON_AddItemToObject(r, "poids", en_json(poids));
        cJSON_AddItemToObject(r, "sortie", en_json(sortie));
    } else if (!strcmp(commande, "distribution")) {
        struct matrice p = distribution(lire_ligne(champ(d, "scores")), nombre(champ(d, "temperature")), indice(champ(d, "top_k")),
                                        nombre(champ(d, "top_p")));
        cJSON_AddItemToObject(r, "probabilites", cJSON_CreateDoubleArray(p.v, (int)p.colonnes));
    } else if (!strcmp(commande, "tirer")) {
        cJSON_AddNumberToObject(r, "jeton", (double)tirer(lire_ligne(champ(d, "probabilites")), nombre(champ(d, "hasard"))));
    } else {
        refuser("commande inconnue");
    }
}

int main(void)
{
    atexit(vider);
    size_t capacite = 1 << 20, longueur = 0, lus;
    char *texte = allouer(capacite + 1, 1);
    while ((lus = fread(texte + longueur, 1, capacite - longueur, stdin)) > 0)
        longueur += lus;
    if (longueur == capacite)
        refuser("demande de plus d'un mégaoctet");
    cJSON *d = cJSON_ParseWithOpts(texte, NULL, true), *r = cJSON_CreateObject();
    if (!d)
        refuser("JSON illisible");
    traiter(d, r);
    char *rendu = cJSON_PrintUnformatted(r);
    puts(rendu);
    free(rendu);
    cJSON_Delete(r);
    cJSON_Delete(d);
}
