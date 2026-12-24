#define _GNU_SOURCE
#include "http.h"

#include <arpa/inet.h>
#include <netinet/in.h>
#include <netinet/tcp.h>
#include <pthread.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <sys/time.h>
#include <unistd.h>

enum { ENTETES_MAX = 32768, ATTENTE_S = 30 };

static size_t corps_maximum;
static void (*traitement)(struct requete *);

char *entete(const struct requete *r, const char *nom)
{
    size_t n = strlen(nom);
    for (const char *ligne = r->entetes; ligne && *ligne; ligne = strstr(ligne, "\r\n")) {
        ligne += strspn(ligne, "\r\n");
        if (strncasecmp(ligne, nom, n) || ligne[n] != ':')
            continue;
        const char *valeur = ligne + n + 1 + strspn(ligne + n + 1, " \t");
        return strndup(valeur, strcspn(valeur, "\r\n"));
    }
    return NULL;
}

bool envoyer(int prise, const void *octets, size_t longueur)
{
    for (const char *o = octets; longueur;) {
        ssize_t n = send(prise, o, longueur, MSG_NOSIGNAL); /* Sans ce drapeau, un client parti tuerait tout le programme. */
        if (n <= 0)
            return false;
        o += n;
        longueur -= (size_t)n;
    }
    return true;
}

static const char *raison(int code)
{
    static const struct { int code; const char *texte; } RAISONS[] = {{200, "OK"}, {202, "Accepted"}, {304, "Not Modified"}, {400, "Bad Request"},
        {401, "Unauthorized"}, {402, "Payment Required"}, {403, "Forbidden"}, {404, "Not Found"}, {409, "Conflict"}, {410, "Gone"}, {413, "Content Too Large"},
        {422, "Unprocessable Content"}, {429, "Too Many Requests"}, {502, "Bad Gateway"}, {503, "Service Unavailable"}};
    for (size_t i = 0; i < sizeof RAISONS / sizeof *RAISONS; i++)
        if (RAISONS[i].code == code)
            return RAISONS[i].texte;
    return "Unknown";
}

bool repondre(const struct requete *r, int code, const char *type, const char *entetes, const void *corps, size_t longueur)
{
    char *debut;
    int n = asprintf(&debut, "HTTP/1.1 %d %s\r\nContent-Type: %s\r\nContent-Length: %zu\r\nConnection: close\r\n%s\r\n", code, raison(code), type, longueur, entetes);
    bool parti = n < 0 || !envoyer(r->prise, debut, (size_t)n) || !envoyer(r->prise, corps, longueur);
    if (n >= 0)
        free(debut);
    return !parti;
}

bool commencer_flux(const struct requete *r, const char *entetes)
{
    char *debut;
    int n = asprintf(&debut, "HTTP/1.1 200 OK\r\nContent-Type: text/event-stream\r\nCache-Control: no-store\r\nConnection: close\r\n%s\r\n", entetes);
    bool parti = n < 0 || !envoyer(r->prise, debut, (size_t)n);
    if (n >= 0)
        free(debut);
    return !parti;
}

/* Lit le corps annoncé. « deja » octets sont arrivés avec les en-têtes. */
static void lire_corps(struct requete *r, const char *debut, size_t deja)
{
    char *taille = entete(r, "Content-Length"), *attente = entete(r, "Expect");
    if (taille && *taille && strspn(taille, "0123456789") == strlen(taille) && strlen(taille) < 10 && (size_t)atol(taille) <= corps_maximum) {
        size_t n = (size_t)atol(taille);
        r->corps = malloc(n + 1);
        if (attente) /* Un gros envoi peut demander la permission d'abord. */
            envoyer(r->prise, "HTTP/1.1 100 Continue\r\n\r\n", 25);
        if (r->corps) {
            r->longueur = deja < n ? deja : n;
            memcpy(r->corps, debut, r->longueur);
            for (ssize_t lus; r->longueur < n && (lus = recv(r->prise, r->corps + r->longueur, n - r->longueur, 0)) > 0;)
                r->longueur += (size_t)lus;
            r->corps[r->longueur] = '\0';
            if (r->longueur < n) { /* Coupé en route. */
                free(r->corps);
                r->corps = NULL;
            }
        }
    }
    free(taille);
    free(attente);
}

static void *connexion(void *contexte)
{
    struct requete r = {.prise = (int)(intptr_t)contexte};
    char *tampon = malloc(ENTETES_MAX + 1), *fin = NULL;
    size_t recus = 0;
    for (ssize_t n; tampon && !fin && recus < ENTETES_MAX && (n = recv(r.prise, tampon + recus, ENTETES_MAX - recus, 0)) > 0;) {
        recus += (size_t)n;
        tampon[recus] = '\0';
        fin = strstr(tampon, "\r\n\r\n");
    }
    if (fin && sscanf(tampon, "%7s %1023s HTTP/1.", r.methode, r.chemin) == 2) {
        *fin = '\0';
        r.entetes = strstr(tampon, "\r\n");
        lire_corps(&r, fin + 4, recus - (size_t)(fin + 4 - tampon));
        traitement(&r);
        free(r.corps);
    }
    /* Fermer avec des octets non lus ferait perdre la réponse au client : on finit de lire, dans une limite raisonnable. */
    shutdown(r.prise, SHUT_WR);
    setsockopt(r.prise, SOL_SOCKET, SO_RCVTIMEO, &(struct timeval){.tv_sec = 1}, sizeof(struct timeval));
    for (int tours = 0; tampon && tours < 256 && recv(r.prise, tampon, ENTETES_MAX, 0) > 0; tours++)
        ;
    close(r.prise);
    free(tampon);
    return NULL;
}

void servir(const char *hote, int port, size_t corps_max, void (*pret)(int), void (*traiter)(struct requete *))
{
    int ecoute = socket(AF_INET, SOCK_STREAM, 0), oui = 1;
    struct sockaddr_in a = {.sin_family = AF_INET, .sin_port = htons((uint16_t)port)};
    setsockopt(ecoute, SOL_SOCKET, SO_REUSEADDR, &oui, sizeof oui);
    if (ecoute < 0 || inet_pton(AF_INET, hote, &a.sin_addr) != 1 || bind(ecoute, (struct sockaddr *)&a, sizeof a) || listen(ecoute, 128)) {
        perror("ouverture du port");
        return;
    }
    corps_maximum = corps_max;
    traitement = traiter;
    if (pret)
        pret(port);
    for (;;) {
        int prise = accept(ecoute, NULL, NULL);
        if (prise < 0)
            continue;
        setsockopt(prise, SOL_SOCKET, SO_RCVTIMEO, &(struct timeval){.tv_sec = ATTENTE_S}, sizeof(struct timeval));
        setsockopt(prise, SOL_SOCKET, SO_SNDTIMEO, &(struct timeval){.tv_sec = ATTENTE_S}, sizeof(struct timeval));
        setsockopt(prise, IPPROTO_TCP, TCP_NODELAY, &oui, sizeof oui); /* Un mot du modèle part tout de suite, sans attendre le suivant. */
        pthread_t fil;
        if (pthread_create(&fil, NULL, connexion, (void *)(intptr_t)prise))
            close(prise);
        else
            pthread_detach(fil);
    }
}
