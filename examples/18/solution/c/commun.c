#define _GNU_SOURCE
#include "console.h"

#include <cjson/cJSON_Utils.h>
#include <curl/curl.h>
#include <openssl/evp.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/random.h>
#include <time.h>

bool refuser(struct arret *a, int code, const char *format, ...)
{
    va_list v;
    va_start(v, format);
    a->genre = REFUS;
    a->code = code;
    vsnprintf(a->raison, sizeof a->raison, format, v);
    va_end(v);
    return false;
}

bool tomber(struct arret *a, const char *format, ...)
{
    va_list v;
    va_start(v, format);
    a->genre = PANNE;
    a->code = 502;
    vsnprintf(a->raison, sizeof a->raison, format, v);
    va_end(v);
    return false;
}

const char *reglage(const char *nom, const char *defaut)
{
    const char *v = getenv(nom);
    return v && *v ? v : defaut;
}

cJSON *champ(const cJSON *objet, const char *nom)
{
    return cJSON_IsObject(objet) ? cJSON_GetObjectItemCaseSensitive(objet, nom) : NULL;
}

const char *chaine(const cJSON *objet, const char *nom)
{
    const char *v = cJSON_GetStringValue(champ(objet, nom));
    return v ? v : "";
}

cJSON *objet(const char *format, ...)
{
    cJSON *o = cJSON_CreateObject();
    va_list v;
    va_start(v, format);
    while (*format) {
        char nom[64];
        int n = (int)strcspn(format, " "); /* « ag-ui:tool-execution:s » : le type suit le dernier deux-points. */
        snprintf(nom, sizeof nom, "%.*s", n - 2, format);
        cJSON *valeur = NULL;
        switch (format[n - 1]) {
        case 's': {
            const char *s = va_arg(v, const char *);
            valeur = s ? cJSON_CreateString(s) : NULL;
            break;
        }
        case 'i': valeur = cJSON_CreateNumber((double)va_arg(v, long long)); break;
        case 'b': valeur = cJSON_CreateBool(va_arg(v, int)); break;
        case 'j': valeur = va_arg(v, cJSON *); break;
        case 'c': valeur = cJSON_Duplicate(va_arg(v, const cJSON *), true); break;
        default: abort(); /* Une faute de frappe dans un format est une erreur de programme. */
        }
        cJSON_AddItemToObject(o, nom, valeur ? valeur : cJSON_CreateNull());
        format += n;
        format += strspn(format, " ");
    }
    va_end(v);
    return o;
}

cJSON *liste(cJSON *seul)
{
    cJSON *l = cJSON_CreateArray();
    cJSON_AddItemToArray(l, seul);
    return l;
}

static void trier(cJSON *o) /* cJSON_Utils ne trie qu'un niveau à la fois. */
{
    cJSONUtils_SortObjectCaseSensitive(cJSON_IsObject(o) ? o : NULL);
    for (cJSON *enfant = o ? o->child : NULL; enfant; enfant = enfant->next)
        trier(enfant);
}

char *canon(const cJSON *o)
{
    cJSON *copie = cJSON_Duplicate(o, true);
    trier(copie);
    char *texte = copie ? cJSON_PrintUnformatted(copie) : strdup("null");
    cJSON_Delete(copie);
    return texte;
}

static void hexa(const unsigned char *octets, int n, char *sortie)
{
    for (int i = 0; i < n; i++)
        sprintf(sortie + 2 * i, "%02x", octets[i]);
}

void empreinte(const char *texte, char sortie[EMPREINTE])
{
    unsigned char resume[EVP_MAX_MD_SIZE];
    EVP_Digest(texte, strlen(texte), resume, NULL, EVP_sha256(), NULL);
    hexa(resume, 32, sortie);
}

void identifiant(char sortie[IDENT])
{
    unsigned char o[16];
    if (getrandom(o, sizeof o, 0) != sizeof o)
        abort();
    hexa(o, sizeof o, sortie);
}

long long maintenant(void)
{
    struct timespec t;
    clock_gettime(CLOCK_REALTIME, &t);
    return (long long)t.tv_sec * 1000 + t.tv_nsec / 1000000;
}

void iso(long long ms, char sortie[DATE])
{
    time_t s = (time_t)(ms / 1000);
    struct tm d;
    gmtime_r(&s, &d);
    size_t n = strftime(sortie, DATE, "%Y-%m-%dT%H:%M:%S", &d);
    snprintf(sortie + n, DATE - n, ".%03dZ", (int)(ms % 1000));
}

void ajouter(struct texte *t, const char *octets, size_t n)
{
    char *plus = realloc(t->texte, t->longueur + n + 1);
    if (!plus)
        abort(); /* Plus de mémoire : rien d'utile à faire ici. */
    memcpy(plus + t->longueur, octets, n);
    t->texte = plus;
    t->longueur += n;
    t->texte[t->longueur] = '\0';
}

static size_t recevoir(char *octets, size_t un, size_t n, void *contexte)
{
    const struct appel *a = contexte;
    return a->recevoir(a->contexte, octets, un * n) ? un * n : 0;
}

/* curl appelle cette fonction au moins une fois par seconde, même dans le silence. Rendre 1 coupe la connexion. */
static int surveiller(void *stop, curl_off_t a, curl_off_t b, curl_off_t c, curl_off_t d)
{
    (void)a, (void)b, (void)c, (void)d;
    return stop && atomic_load((atomic_bool *)stop);
}

long appeler(const struct appel *a)
{
    CURL *c = curl_easy_init();
    char *envoi = a->corps ? cJSON_PrintUnformatted(a->corps) : NULL;
    struct curl_slist *entetes = curl_slist_append(NULL, "Content-Type: application/json");
    if (a->entete)
        entetes = curl_slist_append(entetes, a->entete);
    curl_easy_setopt(c, CURLOPT_URL, a->url);
    curl_easy_setopt(c, CURLOPT_HTTPHEADER, entetes);
    curl_easy_setopt(c, CURLOPT_NOSIGNAL, 1L);
    if (envoi)
        curl_easy_setopt(c, CURLOPT_POSTFIELDS, envoi);
    if (a->flux) {
        curl_easy_setopt(c, CURLOPT_CONNECTTIMEOUT, a->secondes);
        curl_easy_setopt(c, CURLOPT_LOW_SPEED_LIMIT, 1L);
        curl_easy_setopt(c, CURLOPT_LOW_SPEED_TIME, a->secondes);
    } else {
        curl_easy_setopt(c, CURLOPT_TIMEOUT, a->secondes);
    }
    curl_easy_setopt(c, CURLOPT_WRITEFUNCTION, recevoir);
    curl_easy_setopt(c, CURLOPT_WRITEDATA, a);
    curl_easy_setopt(c, CURLOPT_NOPROGRESS, 0L);
    curl_easy_setopt(c, CURLOPT_XFERINFOFUNCTION, surveiller);
    curl_easy_setopt(c, CURLOPT_XFERINFODATA, a->stop);
    long code = 0;
    if (curl_easy_perform(c) == CURLE_OK)
        curl_easy_getinfo(c, CURLINFO_RESPONSE_CODE, &code);
    curl_easy_cleanup(c);
    curl_slist_free_all(entetes);
    free(envoi);
    return code;
}
