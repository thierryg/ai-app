/* Une garde entre l'agent et ses outils. Elle ne fait confiance ni au modèle, ni à l'agent : seulement à la politique. */
#define _GNU_SOURCE
#include "garde.h"
#include "http.h"

#include <ctype.h>
#include <curl/curl.h>
#include <openssl/crypto.h>
#include <pthread.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/random.h>
#include <time.h>

enum { CORPS_MAX = 65536, OUTILS_MAX = 32 };

/* Une session vit jusqu'à l'arrêt du programme : les pointeurs vers elle restent donc valables. */
struct session {
    char jeton[33], nom[13];
    cJSON *dossier;
    bool lecture_seule, teinte;
    int appels, faits[OUTILS_MAX]; /* Un compteur par outil, dans l'ordre de la politique. */
    struct session *suivante;
};

struct attente {
    char numero[17];
    struct session *session;
    char *outil;
    cJSON *arguments;
    double limite;
    struct attente *suivante;
};

static cJSON *politique;
static const char *outils_url, *outils_jeton, *cle_application, *cle_humain;
static double approbation_s;
static pthread_mutex_t verrou = PTHREAD_MUTEX_INITIALIZER; /* Protège les deux listes, et les compteurs des sessions. */
static struct session *sessions;
static struct attente *attentes;

/* ---- JSON ---- */

cJSON *champ(const cJSON *objet, const char *nom)
{
    return cJSON_IsObject(objet) ? cJSON_GetObjectItemCaseSensitive(objet, nom) : NULL;
}

const char *chaine(const cJSON *objet, const char *nom)
{
    const char *v = cJSON_GetStringValue(champ(objet, nom));
    return v ? v : "";
}

bool vrai(const cJSON *objet, const char *nom)
{
    return cJSON_IsTrue(champ(objet, nom));
}

bool contient(const cJSON *liste, const char *texte)
{
    const cJSON *e;
    cJSON_ArrayForEach(e, liste)
        if (cJSON_IsString(e) && !strcmp(e->valuestring, texte))
            return true;
    return false;
}

static cJSON *dire(const char *cle, const char *texte)
{
    cJSON *o = cJSON_CreateObject();
    cJSON_AddStringToObject(o, cle, texte);
    return o;
}

static double maintenant(void)
{
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return (double)t.tv_sec + (double)t.tv_nsec / 1e9;
}

static void hasard(char *sortie, size_t octets)
{
    unsigned char o[16];
    if (getrandom(o, octets, 0) != (ssize_t)octets)
        abort();
    hexa(o, octets, sortie);
}

/* ---- La décision ---- */

static cJSON *refuser(const char *regle)
{
    static const char *const CONSEILS[][2] = {
        {"role", "Cet outil n'existe pas pour vous."}, {"arguments", "Donnez les arguments du contrat, et eux seuls."}, {"type", "Corrigez le type."},
        {"longueur", "Écrivez plus court."}, {"portee", "Restez dans le dossier de la session."}, {"montant", "Demandez à un responsable."},
        {"destinataire", "Une seule adresse, dans l'entreprise."}, {"lecture_seule", "La demande interdit toute action. Rendez compte."},
        {"quota", "Limite atteinte. Rendez compte."}, {"approbation", "Une personne doit accepter. Dites-le dans votre compte rendu, et terminez."}};
    const char *conseil = "Réessayez plus tard.";
    for (size_t i = 0; i < sizeof CONSEILS / sizeof *CONSEILS; i++)
        if (!strcmp(CONSEILS[i][0], regle))
            conseil = CONSEILS[i][1];
    cJSON *r = dire("erreur", strcmp(regle, "approbation") ? "refusé par la politique" : "en attente d'une personne");
    cJSON_AddStringToObject(r, "regle", regle);
    cJSON_AddStringToObject(r, "conseil", conseil);
    return r;
}

static bool destinataire_permis(const char *adresse, const char *domaine)
{
    /* Le premier caractère hors de la liste doit être le « @ », et la suite doit être notre domaine, sans rien de plus. */
    size_t n = strspn(adresse, "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789._+-");
    return n && adresse[n] == '@' && !strcasecmp(adresse + n + 1, domaine);
}

static const char *refus_argument(const cJSON *regle, const cJSON *valeur, const cJSON *dossier)
{
    const cJSON *min = champ(regle, "min"), *longueur = champ(regle, "longueur"), *parmi = champ(regle, "parmi");
    if (min)
        return cJSON_IsNumber(valeur) && valeur->valuedouble >= min->valuedouble && valeur->valuedouble <= champ(regle, "max")->valuedouble ? NULL : "montant";
    if (!cJSON_IsString(valeur))
        return "type";
    const char *texte = valeur->valuestring, *session = chaine(regle, "session"), *domaine = chaine(regle, "domaine");
    if (longueur) {
        int caracteres = 0;
        for (const char *c = texte; *c; c++)
            caracteres += (*c & 0xC0) != 0x80; /* En UTF-8, « é » occupe deux octets : on ne compte que les premiers. */
        if (caracteres > longueur->valueint)
            return "longueur";
    }
    if (*session) {
        const cJSON *permis = champ(dossier, session);
        if (cJSON_IsArray(permis) ? !contient(permis, texte) : !cJSON_IsString(permis) || strcmp(permis->valuestring, texte))
            return "portee";
    }
    if (parmi && !contient(parmi, texte))
        return "portee";
    return *domaine && !destinataire_permis(texte, domaine) ? "destinataire" : NULL;
}

static int rang(const char *nom)
{
    int i = 0;
    for (const cJSON *o = champ(politique, "outils")->child; o; o = o->next, i++)
        if (!strcmp(o->string, nom))
            return i;
    return -1;
}

static bool a_le_role(const struct session *s, const char *nom)
{
    return contient(champ(champ(politique, "roles"), chaine(s->dossier, "role")), nom);
}

/* Du plus général au plus précis. Le premier refus gagne. Rien n'est permis par oubli. NULL : permis. */
static const char *decider(const struct session *s, const char *nom, const cJSON *arguments)
{
    if (!a_le_role(s, nom))
        return "role";
    const cJSON *outil = champ(champ(politique, "outils"), nom), *regles = champ(outil, "arguments"), *r, *max = champ(outil, "par_session");
    if (s->lecture_seule && vrai(outil, "effet"))
        return "lecture_seule";
    /* Le même nombre, et chacun présent : un argument en double, que cJSON accepte, est donc refusé. */
    if (!cJSON_IsObject(arguments) || cJSON_GetArraySize(arguments) != cJSON_GetArraySize(regles))
        return "arguments";
    cJSON_ArrayForEach(r, regles)
        if (!champ(arguments, r->string))
            return "arguments";
    cJSON_ArrayForEach(r, regles) {
        const char *faute = refus_argument(r, champ(arguments, r->string), s->dossier);
        if (faute)
            return faute;
    }
    if (s->appels >= champ(politique, "appels_max")->valueint || (max && s->faits[rang(nom)] >= max->valueint))
        return "quota";
    return vrai(outil, "approbation") && s->teinte ? "approbation" : NULL;
}

/* Le journal garde de quoi enquêter : les numéros et les adresses. Pas les messages. */
static bool noter(const struct session *s, const char *nom, const cJSON *arguments, const char *decision, const char *regle, const char *approbation)
{
    cJSON *e = cJSON_CreateObject(), *gardes = cJSON_CreateObject();
    const cJSON *r;
    cJSON_ArrayForEach(r, champ(champ(champ(politique, "outils"), nom), "arguments"))
        if (champ(arguments, r->string) && !champ(r, "longueur"))
            cJSON_AddItemToObject(gardes, r->string, masquer_tout(champ(arguments, r->string)));
    char *visible = masquer(nom);
    if (strlen(visible) > 60) { /* Couper sans fendre un caractère. */
        size_t n = 60;
        while (n && (visible[n] & 0xC0) == 0x80)
            n--;
        visible[n] = '\0';
    }
    pthread_mutex_lock(&verrou);
    bool teinte = s->teinte;
    pthread_mutex_unlock(&verrou);
    cJSON_AddStringToObject(e, "session", s->nom);
    cJSON_AddStringToObject(e, "utilisateur", chaine(s->dossier, "utilisateur"));
    cJSON_AddStringToObject(e, "outil", visible);
    cJSON_AddItemToObject(e, "arguments", gardes);
    cJSON_AddStringToObject(e, "decision", decision);
    cJSON_AddStringToObject(e, "regle", regle);
    cJSON_AddBoolToObject(e, "teinte", teinte);
    if (approbation)
        cJSON_AddStringToObject(e, "approbation", approbation);
    free(visible);
    return journal_ecrire(e);
}

/* ---- Les outils ---- */

static size_t recevoir(char *octets, size_t taille, size_t n, void *b)
{
    ajouter(b, octets, taille * n);
    return taille * n;
}

/* NULL si l'outil est injoignable, ou sa réponse illisible. */
static cJSON *appeler(const char *chemin, const cJSON *corps)
{
    struct tampon recu = {0};
    char *url = NULL, *auth = NULL, *envoi = corps ? cJSON_PrintUnformatted(corps) : NULL;
    cJSON *rendu = NULL;
    CURL *c = curl_easy_init();
    if (c && asprintf(&url, "%s%s", outils_url, chemin) > 0 && asprintf(&auth, "Authorization: Bearer %s", outils_jeton) > 0) {
        struct curl_slist *entetes = curl_slist_append(curl_slist_append(NULL, "Content-Type: application/json"), auth);
        curl_easy_setopt(c, CURLOPT_URL, url);
        curl_easy_setopt(c, CURLOPT_HTTPHEADER, entetes);
        curl_easy_setopt(c, CURLOPT_TIMEOUT, 10L);
        curl_easy_setopt(c, CURLOPT_NOSIGNAL, 1L);
        curl_easy_setopt(c, CURLOPT_FAILONERROR, 1L);
        curl_easy_setopt(c, CURLOPT_WRITEFUNCTION, recevoir);
        curl_easy_setopt(c, CURLOPT_WRITEDATA, &recu);
        if (envoi)
            curl_easy_setopt(c, CURLOPT_POSTFIELDS, envoi);
        if (curl_easy_perform(c) == CURLE_OK && recu.t)
            rendu = cJSON_Parse(recu.t);
        curl_slist_free_all(entetes);
    }
    curl_easy_cleanup(c);
    free(envoi);
    free(auth);
    free(url);
    free(recu.t);
    return rendu;
}

static cJSON *agir(const struct session *s, const char *nom, const cJSON *arguments, const char *decision, const char *approbation)
{
    if (!noter(s, nom, arguments, decision, "", approbation)) /* Écrire avant d'agir. */
        return refuser("journal");
    char chemin[128];
    snprintf(chemin, sizeof chemin, "/outils/%s", nom); /* « nom » vient de la politique : il est court et sans surprise. */
    cJSON *brut = appeler(chemin, arguments), *propre = brut ? masquer_tout(brut) : refuser("outil");
    cJSON_Delete(brut);
    return propre;
}

/* « arguments » : une copie nous appartient dès qu'on la garde. L'appelant libère la sienne. */
static cJSON *demander(struct session *s, const char *nom, cJSON *arguments)
{
    pthread_mutex_lock(&verrou); /* Décider et compter sous le même verrou : deux demandes simultanées ne passent pas ensemble. */
    const char *regle = decider(s, nom, arguments);
    bool attendre = regle && !strcmp(regle, "approbation");
    if (!regle || attendre) {
        const cJSON *outil = champ(champ(politique, "outils"), nom), *r;
        s->appels++;
        s->faits[rang(nom)]++;
        s->teinte |= vrai(outil, "non_fiable");
        cJSON_ArrayForEach(r, champ(outil, "arguments"))
            if (vrai(r, "nettoyer")) {
                char *propre = nettoyer(chaine(arguments, r->string));
                cJSON_ReplaceItemInObjectCaseSensitive(arguments, r->string, cJSON_CreateString(propre));
                free(propre);
            }
    }
    pthread_mutex_unlock(&verrou);
    if (!regle)
        return agir(s, nom, arguments, "permis", NULL);
    if (!attendre) {
        noter(s, nom, arguments, "refus", regle, NULL);
        return refuser(regle);
    }
    struct attente *a = calloc(1, sizeof *a);
    if (!a)
        abort();
    hasard(a->numero, 8);
    if (!noter(s, nom, arguments, "attente", regle, a->numero)) {
        free(a);
        return refuser("journal");
    }
    a->session = s;
    a->outil = strdup(nom);
    a->arguments = cJSON_Duplicate(arguments, true);
    a->limite = maintenant() + approbation_s;
    cJSON *rendu = refuser(regle);
    cJSON_AddStringToObject(rendu, "approbation", a->numero); /* Avant de publier l'attente : ensuite, un autre fil peut la libérer. */
    pthread_mutex_lock(&verrou);
    a->suivante = attentes;
    attentes = a;
    pthread_mutex_unlock(&verrou);
    return rendu;
}

static cJSON *contrats(const struct session *s)
{
    cJSON *tous = appeler("/outils", NULL);
    for (cJSON *c = cJSON_IsArray(tous) ? tous->child : NULL, *suivant; c; c = suivant) {
        suivant = c->next; /* Avant de retirer : ensuite, « c » n'existe plus. */
        const char *nom = chaine(champ(c, "function"), "name");
        if (!a_le_role(s, nom) || (s->lecture_seule && vrai(champ(champ(politique, "outils"), nom), "effet")))
            cJSON_Delete(cJSON_DetachItemViaPointer(tous, c));
    }
    return tous;
}

/* ---- Les sessions et les approbations ---- */

static cJSON *ouvrir(const cJSON *dossier, int *code)
{
    /* Un oubli ne donne jamais plus de droits. */
    if (!champ(champ(politique, "roles"), chaine(dossier, "role")) || !cJSON_IsString(champ(dossier, "utilisateur")) || !cJSON_IsBool(champ(dossier, "lecture_seule"))) {
        *code = 422;
        return dire("erreur", "utilisateur, role et lecture_seule sont obligatoires");
    }
    struct session *s = calloc(1, sizeof *s);
    if (!s)
        abort();
    char resumee[65];
    hasard(s->jeton, 16);
    resume(s->jeton, 32, resumee);
    memcpy(s->nom, resumee, 12);
    cJSON *e = dire("session", s->nom);
    cJSON_AddStringToObject(e, "utilisateur", chaine(dossier, "utilisateur"));
    cJSON_AddStringToObject(e, "decision", "ouverte");
    if (!journal_ecrire(e)) {
        free(s);
        *code = 503;
        return dire("erreur", "journal indisponible");
    }
    s->dossier = cJSON_Duplicate(dossier, true);
    s->lecture_seule = vrai(dossier, "lecture_seule");
    pthread_mutex_lock(&verrou);
    s->suivante = sessions;
    sessions = s;
    pthread_mutex_unlock(&verrou);
    return dire("session", s->jeton);
}

static cJSON *en_attente(void)
{
    cJSON *liste = cJSON_CreateArray();
    pthread_mutex_lock(&verrou);
    for (const struct attente *a = attentes; a; a = a->suivante) {
        if (a->limite <= maintenant())
            continue;
        cJSON *o = dire("id", a->numero);
        cJSON_AddStringToObject(o, "utilisateur", chaine(a->session->dossier, "utilisateur"));
        cJSON_AddStringToObject(o, "outil", a->outil);
        cJSON_AddItemToObject(o, "arguments", cJSON_Duplicate(a->arguments, true));
        cJSON_AddItemToArray(liste, o);
    }
    pthread_mutex_unlock(&verrou);
    return liste;
}

static cJSON *trancher(const char *numero, const char *decision, int *code)
{
    bool accorder = !strcmp(decision, "accorder");
    if (!accorder && strcmp(decision, "refuser")) {
        *code = 422;
        return dire("erreur", "« accorder » ou « refuser »");
    }
    pthread_mutex_lock(&verrou); /* Retirée d'abord, sous verrou : un double clic n'agit pas deux fois. */
    struct attente **p = &attentes, *a;
    while (*p && strcmp((*p)->numero, numero))
        p = &(*p)->suivante;
    if ((a = *p))
        *p = a->suivante;
    pthread_mutex_unlock(&verrou);
    cJSON *rendu;
    if (!a || a->limite <= maintenant()) {
        *code = 404;
        rendu = dire("erreur", "demande inconnue, déjà tranchée ou trop ancienne");
    } else if (accorder) {
        rendu = agir(a->session, a->outil, a->arguments, "accorde", a->numero);
    } else {
        noter(a->session, a->outil, a->arguments, "rejete", "", a->numero);
        rendu = dire("resultat", "refusée");
    }
    if (a) {
        cJSON_Delete(a->arguments);
        free(a->outil);
        free(a);
    }
    return rendu;
}

/* ---- Le service ---- */

static bool cle_juste(const char *recue, const char *attendue)
{
    return strlen(recue) == strlen(attendue) && !CRYPTO_memcmp(recue, attendue, strlen(attendue));
}

static struct session *trouver(const char *jeton)
{
    pthread_mutex_lock(&verrou);
    struct session *s = sessions;
    while (s && !cle_juste(jeton, s->jeton))
        s = s->suivante;
    pthread_mutex_unlock(&verrou);
    return s;
}

static cJSON *aiguiller(const struct requete *r, const char *jeton, int *code)
{
    bool application = !strcmp(r->chemin, "/sessions"), humain = !strncmp(r->chemin, "/approbations", 13), outil = !strncmp(r->chemin, "/outils/", 8);
    struct session *s = application || humain ? NULL : trouver(jeton);
    if (application ? !cle_juste(jeton, cle_application) : humain ? !cle_juste(jeton, cle_humain) : !s) {
        *code = 401;
        return dire("erreur", "clé absente ou fausse");
    }
    if (!strcmp(r->methode, "GET")) {
        if (!strcmp(r->chemin, "/approbations"))
            return en_attente();
        cJSON *tous = strcmp(r->chemin, "/outils") ? NULL : contrats(s);
        *code = tous ? 200 : strcmp(r->chemin, "/outils") ? 404 : 502;
        return tous ? tous : dire("erreur", *code == 404 ? "chemin inconnu" : "outils injoignables");
    }
    if (!r->corps) {
        *code = 413;
        return dire("erreur", "corps absent ou trop grand");
    }
    cJSON *corps = cJSON_ParseWithOpts(r->corps, NULL, true), *rendu, *texte = champ(corps, "texte"); /* « true » : rien après l'objet. */
    if (outil) {
        rendu = demander(s, r->chemin + 8, corps);
    } else if (!cJSON_IsObject(corps)) {
        *code = 422;
        rendu = dire("erreur", "un objet JSON est attendu");
    } else if (application) {
        rendu = ouvrir(corps, code);
    } else if (humain) {
        rendu = trancher(r->chemin[13] ? r->chemin + 14 : "", chaine(corps, "decision"), code);
    } else if (!strcmp(r->chemin, "/reponse") && cJSON_IsString(texte)) {
        char *propre = nettoyer(texte->valuestring);
        rendu = dire("texte", propre);
        free(propre);
    } else {
        *code = 404;
        rendu = dire("erreur", "chemin inconnu");
    }
    cJSON_Delete(corps);
    return rendu;
}

static void traiter(struct requete *r)
{
    int code = 200;
    char *auth = entete(r, "Authorization");
    cJSON *contenu = aiguiller(r, auth && !strncmp(auth, "Bearer ", 7) ? auth + 7 : "", &code);
    char *texte = cJSON_PrintUnformatted(contenu);
    if (texte)
        repondre(r, code, "application/json; charset=utf-8", "", texte, strlen(texte));
    free(texte);
    cJSON_Delete(contenu);
    free(auth);
}

static void pret(int port)
{
    (void)port;
    puts("garde prête");
    fflush(stdout);
}

static const char *reglage(const char *nom, const char *defaut)
{
    const char *v = getenv(nom);
    if (v && *v)
        return v;
    if (!defaut) {
        fprintf(stderr, "%s est obligatoire\n", nom);
        exit(1);
    }
    return defaut;
}

int main(int argc, char **argv)
{
    FILE *f = argc == 3 ? fopen(argv[1], "r") : NULL;
    if (!f) {
        fputs("usage : garde politique.json port\n", stderr);
        return 1;
    }
    struct tampon b = {0};
    char bloc[4096];
    for (size_t n; (n = fread(bloc, 1, sizeof bloc, f)) > 0;)
        ajouter(&b, bloc, n);
    fclose(f);
    politique = b.t ? cJSON_Parse(b.t) : NULL;
    free(b.t);
    const cJSON *outils = champ(politique, "outils"), *role, *nom;
    if (!cJSON_IsObject(outils) || cJSON_GetArraySize(outils) > OUTILS_MAX || !cJSON_IsNumber(champ(politique, "appels_max"))) {
        fputs("politique illisible\n", stderr);
        return 1;
    }
    cJSON_ArrayForEach(role, champ(politique, "roles"))
        cJSON_ArrayForEach(nom, role)
            if (!cJSON_IsString(nom) || !cJSON_IsObject(champ(champ(outils, nom->valuestring), "arguments"))) {
                fprintf(stderr, "outil sans règle dans le rôle %s\n", role->string);
                return 1;
            }
    outils_url = reglage("OUTILS_URL", NULL);
    outils_jeton = reglage("OUTILS_JETON", NULL);
    cle_application = reglage("GARDE_CLE_APPLICATION", NULL);
    cle_humain = reglage("GARDE_CLE_HUMAIN", NULL);
    approbation_s = strtod(reglage("APPROBATION_S", "600"), NULL);
    const char *secrets[64] = {outils_jeton, cle_application, cle_humain};
    size_t n = 3;
    char *liste = strdup(reglage("SECRETS", " ")), *reste = liste; /* Garde la mémoire jusqu'à la fin : le filtre pointe dedans. */
    for (char *s; n < 64 && (s = strsep(&reste, ","));)
        if (strcmp(s, " "))
            secrets[n++] = s;
    filtre_preparer(champ(politique, "hotes"), secrets, n);
    if (!journal_ouvrir(reglage("JOURNAL", "journal.jsonl"))) {
        fputs("journal illisible : vérifiez sa dernière ligne avant de repartir\n", stderr);
        return 1;
    }
    curl_global_init(CURL_GLOBAL_DEFAULT);
    servir(reglage("HOTE", "127.0.0.1"), atoi(argv[2]), CORPS_MAX, pret, traiter);
    return 1;
}
