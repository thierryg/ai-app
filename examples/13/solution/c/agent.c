/* Un agent borné, sans framework : une machine à états, un journal, et une fin que le programme vérifie. */
#define _GNU_SOURCE
#include <cjson/cJSON.h>
#include <curl/curl.h>
#include <stdarg.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

enum { REPETITIONS = 3, ERREURS = 3, REFUS = 2 };

/* L'état d'une mission. « etat » non nul : la mission est finie, « reponse » dit pourquoi. */
struct mission {
    const cJSON *regles; /* Consignes et schémas, communs aux sept langages. Appartient à main. */
    char *tache, *reponse;
    const char *etat;
    bool planifier, critiquer;
    int tours, erreurs, refus, tours_max, secondes_max;
    double jetons, jetons_max;
    time_t debut;
    cJSON *journal, *plan, *messages, *contrats, *outils;
    cJSON *effets;     /* objet : nom d'outil → vrai */
    cJSON *a_verifier; /* objet : service touché, pas encore relu en marche */
    cJSON *vus;        /* objet : appel et résultat → nombre */
    int changements;   /* réparations réussies depuis le début */
};

/* ---- Petits services ---- */

/* Une chaîne formatée, à libérer. */
__attribute__((format(printf, 1, 2))) static char *composer(const char *format, ...)
{
    char *texte;
    va_list arguments;
    va_start(arguments, format);
    if (vasprintf(&texte, format, arguments) < 0)
        exit(1);
    va_end(arguments);
    return texte;
}

/* Remplace *texte par le résultat, et libère l'ancien. */
static void remplacer(char **texte, char *nouveau)
{
    free(*texte);
    *texte = nouveau;
}

static const char *variable(const char *nom, const char *defaut)
{
    const char *valeur = getenv(nom);
    return valeur && *valeur ? valeur : defaut;
}

static cJSON *champ(const cJSON *objet, const char *nom)
{
    return cJSON_GetObjectItemCaseSensitive(objet, nom);
}

static const char *chaine(const cJSON *objet, const char *nom)
{
    const char *valeur = cJSON_GetStringValue(champ(objet, nom));
    return valeur ? valeur : "";
}

static double nombre(const cJSON *objet, const char *nom, double defaut)
{
    const cJSON *valeur = champ(objet, nom);
    return cJSON_IsNumber(valeur) ? valeur->valuedouble : defaut;
}

/* Termine la mission. Rend faux, pour écrire « return arreter(…) ». Prend possession de « raison ». */
static bool arreter(struct mission *m, const char *etat, char *raison)
{
    m->etat = etat;
    remplacer(&m->reponse, raison);
    return false;
}

static cJSON *noter(struct mission *m, const char *etat)
{
    cJSON *ligne = cJSON_CreateObject();
    cJSON_AddNumberToObject(ligne, "tour", m->tours);
    cJSON_AddStringToObject(ligne, "etat", etat);
    cJSON_AddItemToArray(m->journal, ligne);
    return ligne;
}

static void dire(cJSON *messages, const char *role, const char *contenu)
{
    cJSON *message = cJSON_CreateObject();
    cJSON_AddStringToObject(message, "role", role);
    cJSON_AddStringToObject(message, "content", contenu);
    cJSON_AddItemToArray(messages, message);
}

static cJSON *erreur(const char *texte, const char *conseil)
{
    cJSON *objet = cJSON_CreateObject();
    cJSON_AddStringToObject(objet, "erreur", texte);
    cJSON_AddStringToObject(objet, "conseil", conseil);
    cJSON_AddTrueToObject(objet, "invalide");
    return objet;
}

struct tampon {
    char *octets;
    size_t longueur;
};

static size_t recevoir(char *octets, size_t unite, size_t quantite, void *destination)
{
    struct tampon *t = destination;
    char *agrandi = realloc(t->octets, t->longueur + unite * quantite + 1);
    if (!agrandi)
        return 0; /* curl arrête alors le transfert. */
    t->octets = agrandi;
    memcpy(t->octets + t->longueur, octets, unite * quantite);
    t->longueur += unite * quantite;
    t->octets[t->longueur] = '\0';
    return unite * quantite;
}

/* GET si « corps » est nul, POST sinon. Rend la réponse, à libérer, ou NULL. */
static cJSON *envoyer(const char *base, const char *chemin, const char *corps)
{
    char *adresse = composer("%s%s", base, chemin);
    struct curl_slist *entetes = curl_slist_append(NULL, "Content-Type: application/json");
    const char *cle = variable("LLM_API_KEY", "");
    if (*cle && base == getenv("LLM_BASE_URL")) { /* Même pointeur : la clé ne part que vers le modèle. */
        char *ligne = composer("Authorization: Bearer %s", cle);
        entetes = curl_slist_append(entetes, ligne);
        free(ligne);
    }
    struct tampon recu = {0};
    CURL *client = curl_easy_init();
    curl_easy_setopt(client, CURLOPT_URL, adresse);
    curl_easy_setopt(client, CURLOPT_HTTPHEADER, entetes);
    if (corps)
        curl_easy_setopt(client, CURLOPT_POSTFIELDS, corps);
    curl_easy_setopt(client, CURLOPT_WRITEFUNCTION, recevoir);
    curl_easy_setopt(client, CURLOPT_WRITEDATA, &recu);
    curl_easy_setopt(client, CURLOPT_TIMEOUT, 120L);
    long code = 0;
    CURLcode retour = curl_easy_perform(client);
    curl_easy_getinfo(client, CURLINFO_RESPONSE_CODE, &code);
    curl_easy_cleanup(client);
    curl_slist_free_all(entetes);
    free(adresse);
    cJSON *reponse = retour == CURLE_OK && code == 200 && recu.octets ? cJSON_Parse(recu.octets) : NULL;
    free(recu.octets);
    return reponse;
}

/* ---- Le modèle, et le budget contrôlé avant chaque appel ---- */

/* Rend le message du modèle, à libérer, ou NULL si la mission s'arrête. Prend possession de « valeur ». */
static cJSON *appeler(struct mission *m, const cJSON *messages, const char *option, cJSON *valeur)
{
    char *raison = m->tours >= m->tours_max                        ? composer("%d tours", m->tours)
                   : m->jetons >= m->jetons_max                    ? composer("%.0f jetons", m->jetons)
                   : difftime(time(NULL), m->debut) >= m->secondes_max ? composer("durée dépassée")
                                                                   : NULL;
    if (raison) {
        cJSON_Delete(valeur);
        arreter(m, "budget", raison);
        return NULL;
    }
    m->tours++;
    cJSON *corps = cJSON_CreateObject();
    cJSON_AddStringToObject(corps, "model", variable("LLM_MODEL", "faux-llm-1"));
    cJSON_AddItemToObject(corps, "messages", cJSON_Duplicate(messages, true));
    cJSON_AddNumberToObject(corps, "temperature", 0);
    cJSON_AddNumberToObject(corps, "max_tokens", 700);
    cJSON_AddItemToObject(corps, option, valeur);
    char *envoi = cJSON_PrintUnformatted(corps);
    cJSON *reponse = envoyer(variable("LLM_BASE_URL", ""), "/chat/completions", envoi);
    cJSON_free(envoi);
    cJSON_Delete(corps);
    m->jetons += nombre(champ(reponse, "usage"), "total_tokens", 0);
    cJSON *choix = cJSON_GetArrayItem(champ(reponse, "choices"), 0);
    const char *fin = chaine(choix, "finish_reason");
    cJSON *message = !strcmp(fin, "stop") || !strcmp(fin, "tool_calls") ? cJSON_DetachItemFromObject(choix, "message") : NULL;
    if (!message)
        arreter(m, "erreur", composer("le modèle n'a pas répondu correctement (%s)", fin));
    cJSON_Delete(reponse);
    return message;
}

static cJSON *structurer(struct mission *m, const char *consigne, const char *demande, const char *schema)
{
    cJSON *messages = cJSON_CreateArray(), *format = cJSON_CreateObject();
    dire(messages, "system", chaine(m->regles, consigne));
    dire(messages, "user", demande);
    cJSON_AddStringToObject(format, "type", "json_schema");
    cJSON *details = cJSON_AddObjectToObject(format, "json_schema");
    cJSON_AddStringToObject(details, "name", "reponse");
    cJSON_AddTrueToObject(details, "strict");
    cJSON_AddItemToObject(details, "schema", cJSON_Duplicate(champ(m->regles, schema), true));
    cJSON *message = appeler(m, messages, "response_format", format);
    cJSON *reponse = message ? cJSON_Parse(chaine(message, "content")) : NULL;
    if (message && !reponse)
        arreter(m, "erreur", composer("réponse illisible"));
    cJSON_Delete(message);
    cJSON_Delete(messages);
    return reponse;
}

/* ---- Les états. Chacun rend faux si la mission s'arrête. ---- */

static bool planifier(struct mission *m)
{
    char *texte = composer("Outils :\n");
    const cJSON *element;
    cJSON_ArrayForEach(element, m->contrats)
    {
        const cJSON *f = champ(element, "function");
        remplacer(&texte, composer("%s- %s : %s\n", texte, chaine(f, "name"), chaine(f, "description")));
    }
    remplacer(&texte, composer("%s\nMission : %s", texte, m->tache));
    cJSON *recu = structurer(m, "plan", texte, "schema_plan");
    if (!recu) {
        free(texte);
        return false;
    }
    cJSON_Delete(m->plan);
    m->plan = cJSON_DetachItemFromObject(recu, "etapes");
    cJSON_Delete(recu);
    cJSON_AddNumberToObject(noter(m, "planifier"), "etapes", cJSON_GetArraySize(m->plan));
    remplacer(&texte, composer("%s\n\nPlan proposé, à adapter selon ce que tu constates :", m->tache));
    int numero = 0;
    cJSON_ArrayForEach(element, m->plan)
    {
        const char *etape = cJSON_GetStringValue(element);
        remplacer(&texte, composer("%s\n%d. %s", texte, ++numero, etape ? etape : ""));
    }
    cJSON_ReplaceItemInObject(cJSON_GetArrayItem(m->messages, 1), "content", cJSON_CreateString(texte));
    free(texte);
    return true;
}

static bool connu(const struct mission *m, const char *nom)
{
    const cJSON *contrat;
    cJSON_ArrayForEach(contrat, m->contrats)
    {
        if (!strcmp(chaine(champ(contrat, "function"), "name"), nom))
            return true;
    }
    return false;
}

/* Exécute un outil. Rend le contenu à transmettre au modèle, à libérer, ou NULL si la mission s'arrête. */
static char *agir(struct mission *m, const cJSON *fonction)
{
    const char *nom = chaine(fonction, "name"), *texte = chaine(fonction, "arguments");
    cJSON *arguments = cJSON_Parse(texte), *resultat;
    if (!connu(m, nom)) {
        resultat = erreur("outil inconnu", "Utilisez un outil de la liste.");
    } else if (!arguments) {
        resultat = erreur("les arguments ne sont pas du JSON", "Envoyez un objet.");
    } else {
        char *chemin = composer("/outils/%s", nom);
        resultat = envoyer(variable("OUTILS_URL", ""), chemin, texte);
        free(chemin);
    }
    if (!resultat) {
        cJSON_Delete(arguments);
        arreter(m, "erreur", composer("le service d'outils ne répond pas"));
        return NULL;
    }
    bool reussi = !champ(resultat, "erreur");
    char *service = composer("%s", chaine(arguments, "service"));
    cJSON *ligne = noter(m, "agir");
    cJSON_AddStringToObject(ligne, "outil", nom);
    cJSON_AddStringToObject(ligne, "statut", reussi ? "ok" : "erreur");
    cJSON_AddItemToObject(ligne, "arguments", arguments ? arguments : cJSON_CreateObject()); /* Le journal en devient propriétaire. */
    bool effet = champ(m->effets, nom);
    if (effet) {
        m->changements += reussi;
        if (!champ(resultat, "invalide") && !champ(m->a_verifier, service)) /* Un appel refusé n'a rien touché. */
            cJSON_AddTrueToObject(m->a_verifier, service);
    } else if (!strcmp(nom, "lire_etat") && !strcmp(chaine(champ(resultat, "resultat"), "etat"), "en marche")) {
        cJSON_DeleteItemFromObjectCaseSensitive(m->a_verifier, service);
    }
    free(service);
    char *imprime = cJSON_PrintUnformatted(resultat), *contenu = composer("%s", imprime), *cle;
    /* Une lecture refaite après une réparation n'est pas une répétition : le monde a changé. */
    cle = composer("%s\n%s\n%s\n%d", nom, texte, imprime, effet ? 0 : m->changements);
    cJSON_free(imprime);
    cJSON_Delete(resultat);
    double fois = nombre(m->vus, cle, 0) + 1;
    cJSON_DeleteItemFromObjectCaseSensitive(m->vus, cle);
    cJSON_AddNumberToObject(m->vus, cle, fois);
    free(cle);
    m->erreurs = reussi ? 0 : m->erreurs + 1;
    if (fois >= REPETITIONS)
        arreter(m, "boucle", composer("%s répété %d fois, avec le même résultat", nom, REPETITIONS));
    else if (m->erreurs == ERREURS)
        arreter(m, "echec", composer("%d erreurs d'outil de suite", ERREURS));
    if (m->etat) {
        free(contenu);
        return NULL;
    }
    return contenu;
}

/* Le modèle dit avoir fini. Ce contrôle ne lui demande pas son avis : il relit le journal. Rend ce qui manque, ou NULL. */
static char *verifier(const struct mission *m, const cJSON *fin)
{
    const char *issue = chaine(fin, "issue");
    if ((strcmp(issue, "resolu") && strcmp(issue, "impossible") && strcmp(issue, "information")) || !*chaine(fin, "compte_rendu"))
        return composer("issue ou compte_rendu manquant");
    if (strcmp(issue, "resolu") || !cJSON_GetArraySize(m->a_verifier))
        return NULL;
    char *noms = composer("%s", "");
    const cJSON *service;
    cJSON_ArrayForEach(service, m->a_verifier) remplacer(&noms, composer("%s%s%s", noms, *noms ? ", " : "", service->string));
    char *manque = composer("rien ne prouve que %s fonctionne : appelle lire_etat, puis répare ou termine avec « impossible »", noms);
    free(noms);
    return manque;
}

static char *critiquer(struct mission *m, const cJSON *fin)
{
    char *texte = composer("Demande : %s\n\nJournal :\n", m->tache);
    const cJSON *ligne;
    cJSON_ArrayForEach(ligne, m->journal)
    {
        char *imprimee = cJSON_PrintUnformatted(ligne);
        remplacer(&texte, composer("%s%s\n", texte, imprimee));
        cJSON_free(imprimee);
    }
    char *imprimee = cJSON_PrintUnformatted(fin);
    remplacer(&texte, composer("%s\nCompte rendu : %s", texte, imprimee));
    cJSON_free(imprimee);
    cJSON *avis = structurer(m, "critique", texte, "schema_critique");
    free(texte);
    if (!avis)
        return NULL; /* m->etat est rempli : la boucle s'arrêtera. */
    bool accepte = cJSON_IsTrue(champ(avis, "accepte"));
    cJSON_AddStringToObject(noter(m, "critiquer"), "statut", accepte ? "accepte" : "refuse");
    const char *manque = chaine(avis, "manque");
    char *raison = accepte ? NULL : composer("%s", *manque ? manque : "travail refusé par la relecture");
    cJSON_Delete(avis);
    return raison;
}

static bool refuser(struct mission *m, const char *raison)
{
    cJSON_AddStringToObject(noter(m, "refuser"), "raison", raison);
    return ++m->refus <= REFUS || arreter(m, "echec", composer("fin refusée : %s", raison));
}

/* Traite un appel à « terminer ». Rend le contenu à transmettre si la fin est refusée, NULL si la mission est finie. */
static char *terminer(struct mission *m, const cJSON *fonction)
{
    cJSON *fin = cJSON_Parse(chaine(fonction, "arguments"));
    char *manque = verifier(m, fin), *contenu = NULL;
    if (!manque && m->critiquer) {
        m->critiquer = false; /* Une seule relecture. */
        manque = critiquer(m, fin);
    }
    if (m->etat) {
        /* La relecture a épuisé le budget, ou a échoué. */
    } else if (!manque) {
        const char *issue = chaine(fin, "issue");
        cJSON_AddStringToObject(noter(m, "terminer"), "statut", issue);
        arreter(m, !strcmp(issue, "resolu") ? "resolu" : !strcmp(issue, "impossible") ? "impossible" : "information",
                composer("%s", chaine(fin, "compte_rendu")));
    } else if (refuser(m, manque)) {
        cJSON *objet = erreur("mission non terminée", manque);
        char *imprime = cJSON_PrintUnformatted(objet);
        contenu = composer("%s", imprime);
        cJSON_free(imprime);
        cJSON_Delete(objet);
    }
    free(manque);
    cJSON_Delete(fin);
    return contenu;
}

/* ---- La boucle ---- */

static bool preparer(struct mission *m)
{
    m->contrats = envoyer(variable("OUTILS_URL", ""), "/outils", NULL);
    if (!m->contrats)
        return arreter(m, "erreur", composer("le service d'outils ne répond pas"));
    cJSON *contrat;
    cJSON_ArrayForEach(contrat, m->contrats)
    {
        if (cJSON_IsTrue(champ(contrat, "effet")))
            cJSON_AddTrueToObject(m->effets, chaine(champ(contrat, "function"), "name"));
        cJSON_DeleteItemFromObjectCaseSensitive(contrat, "effet");
    }
    m->outils = cJSON_Duplicate(m->contrats, true);
    cJSON_AddItemToArray(m->outils, cJSON_Duplicate(champ(m->regles, "terminer"), true));
    return true;
}

static bool avancer(struct mission *m)
{
    cJSON *message = appeler(m, m->messages, "tools", cJSON_Duplicate(m->outils, true));
    if (!message)
        return false;
    cJSON_AddItemToArray(m->messages, message); /* La discussion en devient propriétaire : « appels » reste valable. */
    const cJSON *appels = champ(message, "tool_calls"), *appel;
    if (!cJSON_GetArraySize(appels)) { /* Du texte sans outil : ce n'est pas une fin. */
        dire(m->messages, "user", "Continue avec un outil, ou appelle « terminer ».");
        return refuser(m, "aucun outil appelé");
    }
    cJSON_ArrayForEach(appel, appels)
    {
        const cJSON *fonction = champ(appel, "function");
        char *contenu = strcmp(chaine(fonction, "name"), "terminer") ? agir(m, fonction) : terminer(m, fonction);
        if (!contenu)
            return false;
        cJSON *resultat = cJSON_CreateObject();
        cJSON_AddStringToObject(resultat, "role", "tool");
        cJSON_AddStringToObject(resultat, "tool_call_id", chaine(appel, "id"));
        cJSON_AddStringToObject(resultat, "content", contenu);
        cJSON_AddItemToArray(m->messages, resultat);
        free(contenu);
    }
    return true;
}

static void traiter(const cJSON *regles, const char *ligne)
{
    cJSON *demande = cJSON_Parse(ligne);
    const cJSON *budget = champ(demande, "budget");
    struct mission m = {
        .regles = regles, .tache = composer("%s", chaine(demande, "tache")), .debut = time(NULL),
        .planifier = !strcmp(chaine(demande, "mode"), "plan"), .critiquer = !strcmp(chaine(demande, "mode"), "critique"),
        .tours_max = (int)nombre(budget, "tours", 12), .jetons_max = nombre(budget, "jetons", 40000),
        .secondes_max = (int)nombre(budget, "secondes", 120),
        .journal = cJSON_CreateArray(), .plan = cJSON_CreateArray(), .messages = cJSON_CreateArray(),
        .effets = cJSON_CreateObject(), .a_verifier = cJSON_CreateObject(), .vus = cJSON_CreateObject(),
    };
    dire(m.messages, "system", chaine(regles, "consigne"));
    dire(m.messages, "user", m.tache);
    if (preparer(&m) && (!m.planifier || planifier(&m)))
        while (avancer(&m))
            ;
    cJSON *sortie = cJSON_CreateObject();
    cJSON_AddStringToObject(sortie, "etat", m.etat);
    cJSON_AddStringToObject(sortie, "reponse", m.reponse);
    cJSON_AddNumberToObject(sortie, "tours", m.tours);
    cJSON_AddNumberToObject(sortie, "jetons", m.jetons);
    cJSON_AddItemToObject(sortie, "plan", m.plan);
    cJSON_AddItemToObject(sortie, "journal", m.journal);
    char *texte = cJSON_PrintUnformatted(sortie);
    puts(texte);
    fflush(stdout);
    cJSON_free(texte);
    cJSON *a_liberer[] = {sortie, demande, m.messages, m.contrats, m.outils, m.effets, m.a_verifier, m.vus};
    for (size_t i = 0; i < sizeof a_liberer / sizeof *a_liberer; i++)
        cJSON_Delete(a_liberer[i]);
    free(m.tache);
    free(m.reponse);
}

int main(int argc, char **argv)
{
    FILE *fichier = argc == 2 ? fopen(argv[1], "r") : NULL;
    char *texte = NULL;
    size_t capacite = 0;
    cJSON *regles = NULL;
    if (fichier) {
        if (getdelim(&texte, &capacite, '\0', fichier) > 0) /* Pas d'octet nul dans du JSON : lit tout le fichier. */
            regles = cJSON_Parse(texte);
        fclose(fichier);
    }
    if (!regles) {
        free(texte);
        fputs("erreur : règles illisibles\n", stderr);
        return 2;
    }
    curl_global_init(CURL_GLOBAL_DEFAULT);
    while (getline(&texte, &capacite, stdin) > 0)
        traiter(regles, texte);
    curl_global_cleanup();
    cJSON_Delete(regles);
    free(texte);
    return 0;
}
