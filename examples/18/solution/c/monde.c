/* Le monde où l'agent agit, et le registre des décisions. */
#define _GNU_SOURCE
#include "console.h"

#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

static const char *monde;
static cJSON *contrats, *pour_modele; /* Lus au démarrage, jamais modifiés ensuite : aucun verrou. */
static char registre[1024], precedent[EMPREINTE];
static pthread_mutex_t verrou = PTHREAD_MUTEX_INITIALIZER; /* Protège le registre. */

static bool accumuler(void *contexte, const char *octets, size_t n)
{
    struct texte *t = contexte;
    if (t->longueur + n > 1 << 20)
        return false;
    ajouter(t, octets, n);
    return true;
}

long poster(const char *chemin, const cJSON *corps, const char *cle, cJSON **recu)
{
    char url[1024], entete[160];
    struct texte t = {0};
    snprintf(url, sizeof url, "%s%s", monde, chemin);
    snprintf(entete, sizeof entete, "Idempotency-Key: %s", cle ? cle : "");
    long code = appeler(&(struct appel){.url = url, .corps = corps, .entete = cle ? entete : NULL, .secondes = 30, .recevoir = accumuler, .contexte = &t});
    *recu = code ? cJSON_Parse(t.texte ? t.texte : "") : NULL;
    free(t.texte);
    return *recu ? code : 0;
}

bool connaitre_monde(const char *base)
{
    const cJSON *c;
    monde = base;
    if (!poster("/outils", NULL, NULL, &contrats))
        return false;
    pour_modele = cJSON_CreateArray();
    cJSON_ArrayForEach(c, contrats) cJSON_AddItemToArray(pour_modele, objet("type:s function:c", "function", champ(c, "function")));
    return true;
}

const cJSON *outils(void) { return pour_modele; }

int effet(const char *outil)
{
    const cJSON *c;
    cJSON_ArrayForEach(c, contrats) if (!strcmp(chaine(champ(c, "function"), "name"), outil)) return cJSON_IsTrue(champ(c, "effet"));
    return -1;
}

bool apercu(const char *outil, const cJSON *arguments, cJSON **vu, char marque[EMPREINTE], struct arret *e)
{
    cJSON *demande = objet("outil:s arguments:c", outil, arguments);
    long code = poster("/apercu", demande, NULL, vu);
    if (code == 200) {
        cJSON_AddItemToObject(demande, "vu", cJSON_Duplicate(*vu, true));
        char *texte = canon(demande);
        empreinte(texte, marque);
        free(texte);
    } else {
        code ? refuser(e, 422, "%s", chaine(*vu, "erreur")) : tomber(e, "le monde ne répond pas");
        cJSON_Delete(*vu);
        *vu = NULL;
    }
    cJSON_Delete(demande);
    return *vu != NULL;
}

/* ---- Un fichier où l'on ajoute seulement. Chaque ligne contient l'empreinte de la précédente. ---- */

void ouvrir_registre(const char *dossier)
{
    char *ligne = NULL;
    size_t place = 0;
    snprintf(registre, sizeof registre, "%s/audit.jsonl", dossier);
    memset(precedent, '0', EMPREINTE - 1);
    FILE *f = fopen(registre, "r");
    while (f && getline(&ligne, &place, f) > 0) {
        ligne[strcspn(ligne, "\n")] = '\0';
        empreinte(ligne, precedent);
    }
    if (f)
        fclose(f);
    free(ligne);
}

const char *chemin_registre(void) { return registre; }

bool noter(cJSON *faits, struct arret *e)
{
    char date[DATE];
    iso(maintenant(), date);
    pthread_mutex_lock(&verrou);
    cJSON_AddStringToObject(faits, "le", date);
    cJSON_AddStringToObject(faits, "precedent", precedent);
    char *ligne = canon(faits);
    int fd = open(registre, O_WRONLY | O_APPEND | O_CREAT | O_CLOEXEC, 0600);
    bool ecrit = fd >= 0 && dprintf(fd, "%s\n", ligne) == (int)strlen(ligne) + 1 && !fsync(fd); /* La décision survit à une coupure, avant toute action. */
    if (fd >= 0)
        close(fd);
    if (ecrit)
        empreinte(ligne, precedent);
    pthread_mutex_unlock(&verrou);
    free(ligne);
    cJSON_Delete(faits);
    return ecrit || tomber(e, "registre : écriture impossible");
}
