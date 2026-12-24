#define _GNU_SOURCE
#include "proto.h"

#include <curl/curl.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

void ajouter(struct texte *t, const void *octets, size_t n)
{
    char *plus = realloc(t->o, t->n + n + 1);
    if (!plus)
        abort(); /* Plus de mémoire : rien d'utile à faire ici. */
    if (n)
        memcpy(plus + t->n, octets, n);
    t->o = plus;
    t->n += n;
    t->o[t->n] = '\0';
}

struct texte texte_format(const char *format, ...)
{
    struct texte t = {0};
    va_list v;
    va_start(v, format);
    int n = vasprintf(&t.o, format, v);
    va_end(v);
    if (n < 0)
        abort();
    t.n = (size_t)n;
    return t;
}

/* ---- Écrire ---- */

/* Sept bits par octet. Le huitième dit s'il en reste. */
static void ecrire_entier(struct texte *m, uint64_t v)
{
    unsigned char o[10];
    size_t n = 0;
    for (; v > 127; v >>= 7)
        o[n++] = (unsigned char)(v | 128);
    o[n++] = (unsigned char)v;
    ajouter(m, o, n);
}

void ecrire_nombre(struct texte *m, int champ, uint64_t v)
{
    ecrire_entier(m, (uint64_t)champ << 3);
    ecrire_entier(m, v);
}

static void ecrire_octets(struct texte *m, int champ, const char *o, size_t n)
{
    ecrire_entier(m, (uint64_t)champ << 3 | 2);
    ecrire_entier(m, n);
    ajouter(m, o, n);
}

void ecrire_texte(struct texte *m, int champ, const char *v) { ecrire_octets(m, champ, v, strlen(v)); }

void ecrire_message(struct texte *m, int champ, struct texte contenu)
{
    ecrire_octets(m, champ, contenu.o, contenu.n);
    free(contenu.o);
}

struct texte ecrire_duree(long long ms)
{
    struct texte d = {0};
    ecrire_nombre(&d, 1, (uint64_t)(ms / 1000));
    ecrire_nombre(&d, 2, (uint64_t)(ms % 1000) * 1000000);
    return d;
}

struct texte ecrire_json(const char *json)
{
    struct texte etiquette = {0}, valeur = {0}, valeurs = {0};
    ecrire_texte(&etiquette, 1, "encoding");
    ecrire_texte(&etiquette, 2, "json/plain");
    ecrire_message(&valeur, 1, etiquette);
    ecrire_texte(&valeur, 2, json);
    ecrire_message(&valeurs, 1, valeur);
    return valeurs;
}

/* ---- Lire ---- */

static bool lire_entier(struct vue *reste, uint64_t *v)
{
    *v = 0;
    for (int decalage = 0; decalage < 64 && reste->n; decalage += 7) {
        unsigned char o = (unsigned char)*reste->o++;
        reste->n--;
        *v |= (uint64_t)(o & 127) << decalage;
        if (o < 128)
            return true;
    }
    return false;
}

bool champ_suivant(struct vue *reste, int *champ, uint64_t *nombre, struct vue *valeur)
{
    uint64_t tete, taille = 0;
    *nombre = 0;
    if (!reste->n || !lire_entier(reste, &tete))
        return false;
    int genre = tete & 7;
    if (genre == 0 ? !lire_entier(reste, nombre) : genre == 2 ? !lire_entier(reste, &taille) : genre != 1 && genre != 5)
        return false;
    if (genre == 1 || genre == 5)
        taille = genre == 1 ? 8 : 4;
    if (taille > reste->n) /* La taille vient du réseau : on ne la croit jamais. */
        return false;
    *champ = (int)(tete >> 3);
    *valeur = (struct vue){reste->o, taille};
    reste->o += taille;
    reste->n -= taille;
    return true;
}

struct vue lire_vue(struct vue m, int cherche)
{
    struct vue valeur, trouvee = {0};
    uint64_t nombre;
    for (int champ; champ_suivant(&m, &champ, &nombre, &valeur);)
        if (champ == cherche)
            trouvee = valeur;
    return trouvee;
}

uint64_t lire_nombre(struct vue m, int cherche)
{
    struct vue valeur;
    uint64_t nombre, trouve = 0;
    for (int champ; champ_suivant(&m, &champ, &nombre, &valeur);)
        if (champ == cherche)
            trouve = nombre;
    return trouve;
}

char *copier(struct vue v)
{
    struct texte t = {0};
    ajouter(&t, v.o, v.n);
    return t.o;
}

/* ---- gRPC ---- */

struct reception { struct texte corps; char statut[8], message[256]; };

static size_t recevoir_corps(char *o, size_t un, size_t n, void *contexte)
{
    ajouter(&((struct reception *)contexte)->corps, o, un * n);
    return un * n;
}

/* Le résultat d'un appel gRPC est annoncé APRÈS le corps, dans des en-têtes de fin. */
static size_t recevoir_entete(char *o, size_t un, size_t n, void *contexte)
{
    struct reception *r = contexte;
    int longueur = (int)(un * n);
    while (longueur && strchr("\r\n", o[longueur - 1]))
        longueur--;
    if (longueur > 13 && !strncmp(o, "grpc-status: ", 13))
        snprintf(r->statut, sizeof r->statut, "%.*s", longueur - 13, o + 13);
    if (longueur > 14 && !strncmp(o, "grpc-message: ", 14))
        snprintf(r->message, sizeof r->message, "%.*s", longueur - 14, o + 14);
    return un * n;
}

/* gRPC est un POST en HTTP/2 : un octet « non compressé », quatre octets de taille, puis le message. */
bool appeler_serveur(struct canal *c, const char *methode, struct texte demande, struct texte *reponse)
{
    struct reception r = {0};
    struct texte envoi = {0}, url = texte_format("http://%s/temporal.api.workflowservice.v1.WorkflowService/%s", c->adresse, methode);
    unsigned char tete[5] = {0, (unsigned char)(demande.n >> 24), (unsigned char)(demande.n >> 16), (unsigned char)(demande.n >> 8), (unsigned char)demande.n};
    ajouter(&envoi, tete, sizeof tete);
    ajouter(&envoi, demande.o, demande.n);
    free(demande.o);
    if (!c->curl)
        c->curl = curl_easy_init();
    struct curl_slist *entetes = curl_slist_append(NULL, "Content-Type: application/grpc");
    entetes = curl_slist_append(entetes, "TE: trailers");
    entetes = curl_slist_append(entetes, "grpc-timeout: 70S"); /* Sans délai annoncé, le serveur refuse de garder la demande ouverte. */
    curl_easy_setopt(c->curl, CURLOPT_URL, url.o);
    curl_easy_setopt(c->curl, CURLOPT_HTTP_VERSION, (long)CURL_HTTP_VERSION_2_PRIOR_KNOWLEDGE);
    curl_easy_setopt(c->curl, CURLOPT_HTTPHEADER, entetes);
    curl_easy_setopt(c->curl, CURLOPT_POSTFIELDS, envoi.o);
    curl_easy_setopt(c->curl, CURLOPT_POSTFIELDSIZE_LARGE, (curl_off_t)envoi.n);
    curl_easy_setopt(c->curl, CURLOPT_TIMEOUT, 75L);
    curl_easy_setopt(c->curl, CURLOPT_NOSIGNAL, 1L);
    curl_easy_setopt(c->curl, CURLOPT_WRITEFUNCTION, recevoir_corps);
    curl_easy_setopt(c->curl, CURLOPT_WRITEDATA, &r);
    curl_easy_setopt(c->curl, CURLOPT_HEADERFUNCTION, recevoir_entete);
    curl_easy_setopt(c->curl, CURLOPT_HEADERDATA, &r);
    CURLcode echec = curl_easy_perform(c->curl);
    curl_slist_free_all(entetes);
    free(envoi.o);
    free(url.o);
    bool bon = !echec && !strcmp(r.statut, "0");
    if (!bon)
        fprintf(stderr, "%s : %s\n", methode, echec ? curl_easy_strerror(echec) : r.message);
    if (bon && reponse && r.corps.n > 5)
        ajouter(reponse, r.corps.o + 5, r.corps.n - 5);
    free(r.corps.o);
    return bon;
}
