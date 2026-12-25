/* L'API du cluster : quatre gestes. */
#define _GNU_SOURCE
#include "gitops.h"

#include <curl/curl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

const struct sorte sortes[SORTES] = {
    {"ConfigMap", "v1", "/api/v1", "configmaps"}, {"Service", "v1", "/api/v1", "services"}, {"Deployment", "apps/v1", "/apis/apps/v1", "deployments"}};

struct tampon { char *t; size_t n; };

static CURL *curl;
static const char *base, *espace;
static char panne[CURL_ERROR_SIZE];

const cJSON *champ(const cJSON *objet, const char *cle)
{
    return cJSON_IsObject(objet) ? cJSON_GetObjectItemCaseSensitive(objet, cle) : NULL;
}

const char *meta(const cJSON *objet, const char *genre, const char *cle)
{
    const cJSON *m = champ(objet, "metadata");
    const char *t = cJSON_GetStringValue(champ(genre ? champ(m, genre) : m, cle));
    return t ? t : "";
}

void cluster_ouvrir(const char *url, const char *nom)
{
    base = url;
    espace = nom;
    curl_global_init(CURL_GLOBAL_DEFAULT);
    if (!(curl = curl_easy_init()))
        abort();
}

void cluster_fermer(void)
{
    curl_easy_cleanup(curl);
    curl_global_cleanup();
}

const char *cluster_espace(void) { return espace; }
const char *cluster_panne(void) { return panne; }

static size_t recevoir(char *octets, size_t taille, size_t n, void *ou)
{
    struct tampon *b = ou;
    char *plus = realloc(b->t, b->n + taille * n + 1);
    if (!plus)
        return 0; /* curl arrête l'échange, et le signale. */
    memcpy(plus + b->n, octets, taille * n);
    b->t = plus;
    b->t[b->n += taille * n] = '\0';
    return taille * n;
}

static int appeler(const char *methode, int sorte, const char *nom, const char *question, const cJSON *corps, const char *genre, cJSON **rendu)
{
    const struct sorte *s = &sortes[sorte];
    struct tampon recu = {0};
    char *url = NULL, *type = NULL, *envoi = corps ? cJSON_PrintUnformatted(corps) : NULL;
    size_t n = strlen(base);
    while (n && base[n - 1] == '/')
        n--;
    if (rendu)
        *rendu = NULL;
    if (asprintf(&url, "%.*s%s/namespaces/%s/%s%s%s%s", (int)n, base, s->groupe, espace, s->pluriel, *nom ? "/" : "", nom, question) < 0
        || asprintf(&type, "Content-Type: %s", genre) < 0 || (corps && !envoi))
        abort();
    struct curl_slist *entetes = curl_slist_append(NULL, type);
    curl_easy_reset(curl); /* Oublie les réglages, garde la connexion. */
    curl_easy_setopt(curl, CURLOPT_URL, url);
    curl_easy_setopt(curl, CURLOPT_HTTPHEADER, entetes);
    curl_easy_setopt(curl, CURLOPT_TIMEOUT, 10L);
    curl_easy_setopt(curl, CURLOPT_ERRORBUFFER, panne);
    curl_easy_setopt(curl, CURLOPT_WRITEFUNCTION, recevoir);
    curl_easy_setopt(curl, CURLOPT_WRITEDATA, &recu);
    if (envoi)
        curl_easy_setopt(curl, CURLOPT_POSTFIELDS, envoi);
    curl_easy_setopt(curl, CURLOPT_CUSTOMREQUEST, methode);
    long code = INJOIGNABLE;
    if (curl_easy_perform(curl) == CURLE_OK)
        curl_easy_getinfo(curl, CURLINFO_RESPONSE_CODE, &code);
    curl_easy_setopt(curl, CURLOPT_ERRORBUFFER, NULL);
    if (code == 404 && strcmp(methode, "PATCH")) {
        code = 200;
    } else if (code == 200 || code == 201) {
        cJSON *lu = recu.t ? cJSON_Parse(recu.t) : NULL;
        if (!lu) {
            snprintf(panne, sizeof panne, "réponse illisible");
            code = INJOIGNABLE;
        }
        if (rendu)
            *rendu = lu;
        else
            cJSON_Delete(lu);
    }
    curl_slist_free_all(entetes);
    free(envoi);
    free(type);
    free(url);
    free(recu.t);
    return (int)code;
}

int lire(int sorte, const char *nom, cJSON **rendu)
{
    return appeler("GET", sorte, nom, "", NULL, "application/json", rendu);
}

static int par_nom(const void *a, const void *b)
{
    return strcmp(meta(*(cJSON *const *)a, NULL, "name"), meta(*(cJSON *const *)b, NULL, "name"));
}

int les_notres(int sorte, const char *application, cJSON **rendu)
{
    char *question = NULL;
    cJSON *liste = NULL, **objets;
    if (asprintf(&question, "?labelSelector=cursus%%2Fapplication%%3D%s", application) < 0)
        abort();
    int code = appeler("GET", sorte, "", question, NULL, "application/json", &liste), n = 0;
    free(question);
    cJSON *items = cJSON_IsObject(liste) ? cJSON_DetachItemFromObjectCaseSensitive(liste, "items") : NULL;
    if (!(objets = calloc((size_t)cJSON_GetArraySize(items) + 1, sizeof *objets)))
        abort();
    while (items && items->child)
        objets[n++] = cJSON_DetachItemViaPointer(items, items->child);
    qsort(objets, (size_t)n, sizeof *objets, par_nom);
    *rendu = cJSON_CreateArray();
    for (int i = 0; i < n; i++)
        cJSON_AddItemToArray(*rendu, objets[i]);
    free(objets);
    cJSON_Delete(items);
    cJSON_Delete(liste);
    return code;
}

/* « Server-side apply » : le serveur retient quels champs sont à nous, et retire ceux que nous ne demandons plus. */
int appliquer(int sorte, const cJSON *objet, cJSON **rendu)
{
    return appeler("PATCH", sorte, meta(objet, NULL, "name"), "?fieldManager=cursus&force=true", objet, "application/apply-patch+yaml", rendu);
}

/* Seulement CET objet : s'il a été recréé entre-temps sous le même nom, son uid a changé. */
int supprimer(int sorte, const cJSON *objet)
{
    cJSON *options = cJSON_CreateObject();
    cJSON_AddStringToObject(options, "kind", "DeleteOptions");
    cJSON_AddStringToObject(options, "apiVersion", "v1");
    cJSON_AddStringToObject(options, "propagationPolicy", "Background");
    cJSON_AddStringToObject(cJSON_AddObjectToObject(options, "preconditions"), "uid", meta(objet, NULL, "uid"));
    int code = appeler("DELETE", sorte, meta(objet, NULL, "name"), "", options, "application/json", NULL);
    cJSON_Delete(options);
    return code;
}
