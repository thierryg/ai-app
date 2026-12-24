#define _GNU_SOURCE
#include "equipe.h"

#include <curl/curl.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/random.h>

const char *reglage(const char *nom, const char *defaut)
{
    const char *valeur = getenv(nom);
    return valeur ? valeur : defaut;
}

cJSON *json_env(const char *nom)
{
    cJSON *lu = cJSON_Parse(reglage(nom, ""));
    if (!lu) {
        fprintf(stderr, "%s : JSON attendu\n", nom);
        exit(1);
    }
    return lu;
}

static cJSON *lues;

const cJSON *consignes(void) /* Lues une fois, avant de créer le moindre fil. */
{
    if (lues)
        return lues;
    static char texte[1 << 18];
    FILE *f = fopen(reglage("CONSIGNES", "consignes.json"), "rb");
    size_t n = f ? fread(texte, 1, sizeof texte - 1, f) : 0;
    if (f)
        fclose(f);
    texte[n] = '\0';
    lues = cJSON_Parse(texte);
    if (!lues) {
        fputs("CONSIGNES : fichier illisible\n", stderr);
        exit(1);
    }
    return lues;
}

void identifiant(char sortie[UUID])
{
    unsigned char o[16];
    if (getrandom(o, sizeof o, 0) != sizeof o)
        abort();
    o[6] = (unsigned char)((o[6] & 0x0f) | 0x40); /* UUID, version 4. */
    o[8] = (unsigned char)((o[8] & 0x3f) | 0x80);
    for (int i = 0, k = 0; i < 16; i++)
        k += sprintf(sortie + k, "%s%02x", i == 4 || i == 6 || i == 8 || i == 10 ? "-" : "", o[i]);
}

cJSON *champ(const cJSON *objet, const char *nom)
{
    return cJSON_IsObject(objet) ? cJSON_GetObjectItemCaseSensitive(objet, nom) : NULL;
}

const char *chaine(const cJSON *objet, const char *nom)
{
    const char *valeur = cJSON_GetStringValue(champ(objet, nom));
    return valeur ? valeur : "";
}

void ajouter(struct texte *t, const char *format, ...)
{
    va_list a;
    char *morceau;
    va_start(a, format);
    int n = vasprintf(&morceau, format, a);
    va_end(a);
    char *plus = n < 0 ? NULL : realloc(t->texte, t->longueur + (size_t)n + 1);
    if (!plus)
        abort(); /* Plus de mémoire : rien d'utile à faire ici. */
    memcpy(plus + t->longueur, morceau, (size_t)n + 1);
    t->texte = plus;
    t->longueur += (size_t)n;
    free(morceau);
}

static size_t recevoir(char *octets, size_t un, size_t n, void *contexte)
{
    struct texte *t = contexte;
    if (t->longueur + un * n > OCTETS_MAX)
        return 0;
    ajouter(t, "%.*s", (int)(un * n), octets);
    return un * n;
}

/* curl appelle cette fonction au moins une fois par seconde, même dans le silence. Rendre 1 coupe la connexion. */
static int surveiller(void *arret, curl_off_t a, curl_off_t b, curl_off_t c, curl_off_t d)
{
    (void)a, (void)b, (void)c, (void)d;
    return arret && atomic_load((atomic_bool *)arret);
}

long appeler_http(const char *url, const cJSON *corps, const char *const entetes[2], long secondes, atomic_bool *arret, cJSON **recu)
{
    struct texte t = {0};
    CURL *c = curl_easy_init();
    char *envoi = corps ? cJSON_PrintUnformatted(corps) : NULL;
    struct curl_slist *liste = curl_slist_append(NULL, "Content-Type: application/json");
    for (int i = 0; entetes && i < 2 && entetes[i]; i++)
        liste = curl_slist_append(liste, entetes[i]);
    curl_easy_setopt(c, CURLOPT_URL, url);
    curl_easy_setopt(c, CURLOPT_HTTPHEADER, liste);
    curl_easy_setopt(c, CURLOPT_NOSIGNAL, 1L);
    curl_easy_setopt(c, CURLOPT_TIMEOUT, secondes);
    if (envoi)
        curl_easy_setopt(c, CURLOPT_POSTFIELDS, envoi);
    curl_easy_setopt(c, CURLOPT_WRITEFUNCTION, recevoir);
    curl_easy_setopt(c, CURLOPT_WRITEDATA, &t);
    curl_easy_setopt(c, CURLOPT_NOPROGRESS, 0L);
    curl_easy_setopt(c, CURLOPT_XFERINFOFUNCTION, surveiller);
    curl_easy_setopt(c, CURLOPT_XFERINFODATA, arret);
    long code = 0;
    *recu = NULL;
    if (curl_easy_perform(c) == CURLE_OK && t.texte && (*recu = cJSON_Parse(t.texte)))
        curl_easy_getinfo(c, CURLINFO_RESPONSE_CODE, &code);
    curl_easy_cleanup(c);
    curl_slist_free_all(liste);
    free(envoi);
    free(t.texte);
    return code;
}

static void message(cJSON *messages, const char *role, const char *contenu)
{
    cJSON *m = cJSON_CreateObject();
    cJSON_AddStringToObject(m, "role", role);
    cJSON_AddStringToObject(m, "content", contenu);
    cJSON_AddItemToArray(messages, m);
}

cJSON *modele(const char *consigne, const char *texte, const cJSON *schema, atomic_bool *arret, long long *jetons, const char **raison)
{
    cJSON *corps = cJSON_CreateObject(), *recu, *reponse = NULL;
    cJSON_AddStringToObject(corps, "model", reglage("LLM_MODEL", "faux-llm-1"));
    cJSON_AddNumberToObject(corps, "temperature", 0);
    cJSON_AddNumberToObject(corps, "max_tokens", 600);
    cJSON *messages = cJSON_AddArrayToObject(corps, "messages");
    message(messages, "system", consigne);
    message(messages, "user", texte);
    if (schema) {
        cJSON *format = cJSON_AddObjectToObject(corps, "response_format");
        cJSON_AddStringToObject(format, "type", "json_schema");
        cJSON *detail = cJSON_AddObjectToObject(format, "json_schema");
        cJSON_AddStringToObject(detail, "name", "reponse");
        cJSON_AddTrueToObject(detail, "strict");
        cJSON_AddItemReferenceToObject(detail, "schema", (cJSON *)schema); /* Une référence : cJSON ne libérera pas le schéma. */
    }
    char url[1024], autorisation[1024];
    const char *cle = reglage("LLM_API_KEY", "");
    snprintf(url, sizeof url, "%s/chat/completions", reglage("LLM_BASE_URL", "http://127.0.0.1:11434/v1"));
    snprintf(autorisation, sizeof autorisation, "Authorization: Bearer %s", cle);
    long code = appeler_http(url, corps, (const char *const[2]){*cle ? autorisation : NULL, NULL}, 300, arret, &recu);
    const cJSON *choix = cJSON_GetArrayItem(champ(recu, "choices"), 0), *total = champ(champ(recu, "usage"), "total_tokens");
    const cJSON *contenu = champ(champ(choix, "message"), "content");
    *raison = "le modèle ne répond pas";
    if (code && (code != 200 || strcmp(chaine(choix, "finish_reason"), "stop")))
        *raison = "réponse du modèle inutilisable";
    else if (code && cJSON_IsString(contenu) && cJSON_IsNumber(total)) {
        reponse = schema ? cJSON_Parse(contenu->valuestring) : cJSON_Duplicate(contenu, true);
        *jetons += (long long)total->valuedouble;
    }
    cJSON_Delete(recu);
    cJSON_Delete(corps);
    return reponse;
}

int main(int n, char **a)
{
    curl_global_init(CURL_GLOBAL_DEFAULT);
    if (n == 3 && !strcmp(a[1], "agent"))
        return consignes() ? agent(atoi(a[2])) : 1;
    if (n >= 2 && !strcmp(a[1], "superviseur"))
        return consignes() ? superviseur() : 1;
    fputs("Usage : equipe agent PORT | equipe superviseur\n", stderr);
    return 1;
}
