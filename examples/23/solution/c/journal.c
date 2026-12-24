#define _GNU_SOURCE
#include "garde.h"

#include <fcntl.h>
#include <openssl/evp.h>
#include <pthread.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>

static pthread_mutex_t verrou = PTHREAD_MUTEX_INITIALIZER;
static int fd = -1;
static char dernier[65];

void hexa(const unsigned char *octets, size_t n, char *sortie)
{
    for (size_t i = 0; i < n; i++)
        snprintf(sortie + 2 * i, 3, "%02x", octets[i]);
}

void resume(const char *texte, size_t n, char sortie[65])
{
    unsigned char r[32];
    EVP_Digest(texte, n, r, NULL, EVP_sha256(), NULL);
    hexa(r, sizeof r, sortie);
}

bool journal_ouvrir(const char *chemin)
{
    memset(dernier, '0', 64);
    fd = open(chemin, O_WRONLY | O_CREAT | O_APPEND | O_CLOEXEC, 0600);
    FILE *f = fopen(chemin, "r");
    char *ligne = NULL;
    size_t place = 0;
    bool bon = fd >= 0 && f;
    while (bon && getline(&ligne, &place, f) > 0) {
        cJSON *l = cJSON_Parse(ligne);
        const char *e = chaine(l, "empreinte");
        if ((bon = strlen(e) == 64))
            memcpy(dernier, e, 64);
        cJSON_Delete(l);
    }
    free(ligne);
    if (f)
        fclose(f);
    return bon;
}

bool journal_ecrire(cJSON *evenement)
{
    struct timespec t;
    struct tm utc;
    char date[32], precise[64], empreinte[65];
    clock_gettime(CLOCK_REALTIME, &t);
    strftime(date, sizeof date, "%FT%T", gmtime_r(&t.tv_sec, &utc));
    snprintf(precise, sizeof precise, "%s.%03ldZ", date, t.tv_nsec / 1000000);
    cJSON_AddStringToObject(evenement, "date", precise);
    char *texte = cJSON_PrintUnformatted(evenement), *tout = NULL, *ligne = NULL;
    cJSON_Delete(evenement);

    pthread_mutex_lock(&verrou);
    int n = texte ? asprintf(&tout, "%s%s", dernier, texte) : -1;
    bool bon = n > 0;
    if (bon) {
        resume(tout, (size_t)n, empreinte);
        cJSON *l = cJSON_CreateObject();
        cJSON_AddStringToObject(l, "precedent", dernier);
        cJSON_AddStringToObject(l, "evenement", texte);
        cJSON_AddStringToObject(l, "empreinte", empreinte);
        ligne = cJSON_PrintUnformatted(l);
        cJSON_Delete(l);
        size_t taille = ligne ? strlen(ligne) : 0;
        if ((bon = taille > 0)) {
            ligne[taille] = '\n'; /* À la place du zéro final : on n'écrit que « taille + 1 » octets. */
            bon = write(fd, ligne, taille + 1) == (ssize_t)(taille + 1); /* Une demi-ligne ne prouve rien. */
        }
        if (bon)
            memcpy(dernier, empreinte, sizeof dernier);
    }
    pthread_mutex_unlock(&verrou);
    free(ligne);
    free(tout);
    free(texte);
    return bon;
}
