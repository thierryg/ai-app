/* Pose une question à un modèle par l'API « Chat Completions » et affiche la réponse. */
#include <cjson/cJSON.h>
#include <curl/curl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

enum { USAGE = 2, RESEAU = 3, HTTP = 4, REPONSE = 5 };

struct tampon {
    char *donnees;
    size_t taille;
};

/* Appelée par libcurl à chaque bloc reçu. Renvoyer 0 arrête le transfert. */
static size_t recevoir(char *bloc, size_t taille, size_t nombre, void *contexte)
{
    struct tampon *t = contexte;
    size_t ajout = taille * nombre;
    char *agrandi = realloc(t->donnees, t->taille + ajout + 1);
    if (!agrandi)
        return 0; /* L'ancien bloc reste valide : il sera libéré par l'appelant. */
    memcpy(agrandi + t->taille, bloc, ajout);
    t->donnees = agrandi;
    t->taille += ajout;
    t->donnees[t->taille] = '\0';
    return ajout;
}

static char *construire_corps(const char *modele, const char *question)
{
    char *texte = NULL;
    const char *effort = getenv("LLM_REASONING_EFFORT");
    cJSON *racine = cJSON_CreateObject();
    cJSON *messages = cJSON_AddArrayToObject(racine, "messages");
    cJSON *message = cJSON_CreateObject();
    if (cJSON_AddItemToArray(messages, message) && cJSON_AddStringToObject(racine, "model", modele) &&
        cJSON_AddStringToObject(message, "role", "user") && cJSON_AddStringToObject(message, "content", question) &&
        (!effort || !*effort || cJSON_AddStringToObject(racine, "reasoning_effort", effort)))
        texte = cJSON_PrintUnformatted(racine);
    cJSON_Delete(racine); /* Libère aussi les éléments attachés. */
    return texte;
}

/* Les fonctions de cJSON acceptent NULL : la chaîne d'accès s'interrompt sans danger. */
static int afficher(const char *contenu)
{
    cJSON *racine = cJSON_Parse(contenu);
    cJSON *choix = cJSON_GetArrayItem(cJSON_GetObjectItemCaseSensitive(racine, "choices"), 0);
    cJSON *texte = cJSON_GetObjectItemCaseSensitive(cJSON_GetObjectItemCaseSensitive(choix, "message"), "content");
    cJSON *usage = cJSON_GetObjectItemCaseSensitive(racine, "usage");
    cJSON *entree = cJSON_GetObjectItemCaseSensitive(usage, "prompt_tokens");
    cJSON *sortie = cJSON_GetObjectItemCaseSensitive(usage, "completion_tokens");
    int code = 0;
    if (cJSON_IsString(texte) && cJSON_IsNumber(entree) && cJSON_IsNumber(sortie)) {
        printf("%s\n", texte->valuestring);
        fprintf(stderr, "jetons : %d en entrée, %d en sortie\n", entree->valueint, sortie->valueint);
    } else {
        fprintf(stderr, "erreur : réponse inattendue du serveur\n");
        code = REPONSE;
    }
    cJSON_Delete(racine);
    return code;
}

static int demander(const char *base, const char *modele, const char *cle, const char *question)
{
    int code = 1;
    char url[2048], autorisation[1024];
    struct tampon reponse = {0};
    struct curl_slist *entetes = NULL;
    CURL *client = curl_easy_init();
    char *corps = construire_corps(modele, question);

    /* snprintf renvoie la taille voulue : la comparer évite une adresse tronquée. */
    if (!client || !corps || snprintf(url, sizeof url, "%s/chat/completions", base) >= (int)sizeof url) {
        fprintf(stderr, "erreur : initialisation impossible\n");
        goto fin;
    }
    entetes = curl_slist_append(entetes, "Content-Type: application/json");
    if (cle && *cle) {
        if (snprintf(autorisation, sizeof autorisation, "Authorization: Bearer %s", cle) >= (int)sizeof autorisation) {
            fprintf(stderr, "erreur : clé trop longue\n");
            goto fin;
        }
        entetes = curl_slist_append(entetes, autorisation);
    }
    curl_easy_setopt(client, CURLOPT_URL, url);
    curl_easy_setopt(client, CURLOPT_HTTPHEADER, entetes);
    curl_easy_setopt(client, CURLOPT_POSTFIELDS, corps);
    curl_easy_setopt(client, CURLOPT_WRITEFUNCTION, recevoir);
    curl_easy_setopt(client, CURLOPT_WRITEDATA, &reponse);
    curl_easy_setopt(client, CURLOPT_TIMEOUT, 30L);

    CURLcode etat = curl_easy_perform(client);
    long statut = 0;
    curl_easy_getinfo(client, CURLINFO_RESPONSE_CODE, &statut);
    if (etat != CURLE_OK) {
        fprintf(stderr, "erreur : serveur injoignable : %s\n", curl_easy_strerror(etat));
        code = RESEAU;
    } else if (statut != 200) {
        fprintf(stderr, "erreur : le serveur a répondu HTTP %ld\n", statut);
        code = HTTP;
    } else {
        code = afficher(reponse.donnees ? reponse.donnees : "");
    }

fin: /* Point de sortie unique : tout est libéré, quel que soit le chemin. */
    curl_slist_free_all(entetes);
    curl_easy_cleanup(client);
    free(reponse.donnees);
    free(corps);
    return code;
}

int main(int argc, char **argv)
{
    const char *base = getenv("LLM_BASE_URL");
    const char *modele = getenv("LLM_MODEL");
    if (argc != 2 || !base || !*base) {
        fprintf(stderr, "erreur : usage : LLM_BASE_URL=http://hôte/v1 client \"question\"\n");
        return USAGE;
    }
    curl_global_init(CURL_GLOBAL_DEFAULT);
    int code = demander(base, modele && *modele ? modele : "faux-llm-1", getenv("LLM_API_KEY"), argv[1]);
    curl_global_cleanup();
    return code;
}
