/* Console d'un agent : le flux AG-UI 1.0, les accords, et le registre des décisions. Usage : console PORT */
#define _GNU_SOURCE
#include "console.h"

#include <curl/curl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>

static cJSON *jetons; /* Lus au démarrage, jamais modifiés ensuite. */

static bool repondre_texte(const struct requete *r, int code, const char *genre, const char *texte, size_t n)
{
    repondre(r, code, genre, "X-Content-Type-Options: nosniff\r\nContent-Security-Policy: default-src 'self'; style-src 'unsafe-inline'; frame-ancestors 'none'\r\n", texte, n);
    return true;
}

static bool repondre_objet(const struct requete *r, int code, cJSON *o)
{
    char *texte = cJSON_PrintUnformatted(o);
    repondre_texte(r, code, "application/json", texte, strlen(texte));
    free(texte);
    cJSON_Delete(o);
    return true;
}

static bool repondre_fichier(const struct requete *r, const char *chemin, const char *genre)
{
    struct texte t = {0};
    char bloc[8192];
    FILE *f = fopen(chemin, "rb");
    for (size_t n; f && (n = fread(bloc, 1, sizeof bloc, f)) > 0;)
        ajouter(&t, bloc, n);
    if (f)
        fclose(f);
    repondre_texte(r, 200, genre, t.texte ? t.texte : "", t.longueur);
    free(t.texte);
    return true;
}

static bool servir_page(const struct requete *r)
{
    static const char *const FICHIERS[][3] = {{"/", "page.html", "text/html; charset=utf-8"}, {"/page.mjs", "page.mjs", "text/javascript"}, {"/vue.mjs", "vue.mjs", "text/javascript"}};
    char chemin[1100];
    for (int i = 0; i < 3 && *reglage("PAGE", "") && !strcmp(r->methode, "GET"); i++)
        if (!strcmp(r->chemin, FICHIERS[i][0])) {
            snprintf(chemin, sizeof chemin, "%s/%s", reglage("PAGE", ""), FICHIERS[i][1]);
            return repondre_fichier(r, chemin, FICHIERS[i][2]);
        }
    return false;
}

static bool montrer_apercu(const struct requete *r, const cJSON *corps, struct arret *e)
{
    char marque[EMPREINTE];
    cJSON *vu;
    if (!cJSON_IsObject(champ(corps, "arguments")) || effet(chaine(corps, "outil")) != 1)
        return refuser(e, 400, "attendu : outil, arguments");
    if (!apercu(chaine(corps, "outil"), champ(corps, "arguments"), &vu, marque, e))
        return false;
    cJSON_AddStringToObject(vu, "empreinte", marque);
    return repondre_objet(r, 200, vu);
}

/* « /fils/ID » ou « /fils/ID/annuler ». */
static bool suivre_fil(const struct requete *r, bool lire, const cJSON *qui, struct arret *e)
{
    char ident[1024];
    if (strncmp(r->chemin, "/fils/", 6))
        return refuser(e, 404, "adresse inconnue");
    snprintf(ident, sizeof ident, "%s", r->chemin + 6);
    char *suite = strchr(ident, '/');
    if (lire ? suite != NULL : !suite || strcmp(suite, "/annuler"))
        return refuser(e, 404, "adresse inconnue");
    if (!lire && !exiger(qui, "demander", e))
        return false;
    if (suite)
        *suite = '\0';
    struct fil *f = trouver_fil(ident, false, e);
    if (!f || (!lire && !annuler(f, e)))
        return false;
    if (!lire)
        return repondre_objet(r, 202, objet("etat:s", "arrêt demandé"));
    diffuser(f, r);
    return true;
}

static bool router(const struct requete *r, const cJSON *corps, const cJSON *qui, struct arret *e)
{
    bool lire = !strcmp(r->methode, "GET"), ecrire = !strcmp(r->methode, "POST");
    if (!qui)
        return refuser(e, 401, "jeton absent ou inconnu");
    if (!exiger(qui, "lire", e))
        return false;
    if (lire && !strcmp(r->chemin, "/audit"))
        return repondre_fichier(r, chemin_registre(), "application/x-ndjson");
    if (ecrire && !strcmp(r->chemin, "/apercu"))
        return exiger(qui, "approuver", e) && montrer_apercu(r, corps, e);
    if (ecrire && !strcmp(r->chemin, "/agent")) {
        struct fil *f = demander(corps, qui, e);
        if (f)
            diffuser(f, r);
        return f != NULL;
    }
    return lire || ecrire ? suivre_fil(r, lire, qui, e) : refuser(e, 404, "adresse inconnue");
}

static void traiter(struct requete *r)
{
    struct arret e = {0};
    if (servir_page(r))
        return;
    if (!strcmp(r->methode, "GET") && !strcmp(r->chemin, "/sante")) {
        repondre_objet(r, 200, objet("etat:s", "ok"));
        return;
    }
    bool ecrire = !strcmp(r->methode, "POST"), bon = true;
    cJSON *corps = ecrire && r->corps ? cJSON_ParseWithOpts(r->corps, NULL, true) : NULL;
    if (ecrire && !r->corps)
        bon = refuser(&e, 413, "corps absent ou supérieur à %d octets", CORPS_MAX);
    else if (ecrire && r->longueur && !corps)
        bon = refuser(&e, 400, "JSON illisible");
    if (bon) {
        char *autorisation = entete(r, "Authorization");
        const char *jeton = autorisation ? autorisation : "";
        bon = router(r, corps, champ(jetons, strncmp(jeton, "Bearer ", 7) ? jeton : jeton + 7), &e);
        free(autorisation);
    }
    if (!bon)
        repondre_objet(r, e.code, objet("erreur:s", e.genre == REFUS ? e.raison : "un service ne répond pas"));
    cJSON_Delete(corps);
}

static void annoncer(int port)
{
    printf("console prête sur le port %d\n", port);
    fflush(stdout);
}

int main(int n, char **a)
{
    if (n != 2) {
        fputs("Usage : console PORT\n", stderr);
        return 1;
    }
    curl_global_init(CURL_GLOBAL_DEFAULT);
    mkdir(reglage("DOSSIER", "."), 0700);
    jetons = cJSON_Parse(reglage("JETONS", ""));
    if (!jetons || !connaitre_monde(reglage("MONDE_URL", ""))) {
        fputs(jetons ? "MONDE_URL : le monde ne répond pas\n" : "JETONS : JSON attendu\n", stderr);
        return 1;
    }
    regler_agent();
    ouvrir_registre(reglage("DOSSIER", "."));
    servir(reglage("ADRESSE", "127.0.0.1"), atoi(a[1]), CORPS_MAX, annoncer, traiter);
    return 1;
}
