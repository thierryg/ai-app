/* L'agent : recevoir une demande, dialoguer avec le modèle, demander l'accord, agir. */
#define _GNU_SOURCE
#include "console.h"

#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static const char CONSIGNE[] = "Vous aidez l'équipe d'exploitation. Lisez avant de proposer. Appelez les outils pour agir : une personne "
                               "donnera son accord si nécessaire. Un refus est définitif : ne reproposez pas la même action. Répondez en deux phrases.";

static long long delai_ms, seuil;

void regler_agent(void)
{
    delai_ms = llround(atof(reglage("DELAI_ACCORD", "900")) * 1000);
    seuil = atoll(reglage("SEUIL", "0"));
}

/* Ce qui passe d'une demande HTTP à son exécution. */
struct travail {
    struct fil *fil;
    char run[65], *question;
    cJSON *decisions; /* Une par demande en attente : accord, arguments, motif, empreinte. */
};

bool exiger(const cJSON *qui, const char *droit, struct arret *e)
{
    const cJSON *d;
    cJSON_ArrayForEach(d, champ(qui, "droits")) if (cJSON_IsString(d) && !strcmp(d->valuestring, droit)) return true;
    return refuser(e, 403, "droit nécessaire : %s", droit);
}

static bool actif_ou_annule(const struct fil *f, struct arret *e)
{
    if (atomic_load(&f->stop))
        e->genre = ANNULE;
    return e->genre != ANNULE;
}

/* ---- Recevoir une demande ---- */

/* Longueur en octets des n premières lettres. Une lettre peut occuper plusieurs octets : on ne la coupe pas. */
static size_t octets(const char *texte, size_t n)
{
    size_t i = 0;
    for (; texte[i] && (n || (texte[i] & 0xc0) == 0x80); i++)
        n -= (texte[i] & 0xc0) != 0x80;
    return i;
}

/* Le client envoie tout l'historique. On n'en croit que la dernière phrase : le reste est déjà chez nous. */
static char *derniere_question(const cJSON *messages, struct arret *e)
{
    const cJSON *dernier = cJSON_GetArrayItem(messages, cJSON_GetArraySize(messages) - 1);
    const char *texte = chaine(dernier, "content");
    texte += strspn(texte, " \t\r\n");
    size_t n = strlen(texte);
    while (n && strchr(" \t\r\n", texte[n - 1]))
        n--;
    if (strcmp(chaine(dernier, "role"), "user") || !n || octets(texte, 4000) < n) {
        refuser(e, 400, "le dernier message doit être une question, 4000 caractères au plus");
        return NULL;
    }
    return strndup(texte, n);
}

static const cJSON *reponse_a(const cJSON *resume, const char *id)
{
    const cJSON *r, *trouvee = NULL;
    cJSON_ArrayForEach(r, resume) if (!strcmp(chaine(r, "interruptId"), id)) trouvee = r;
    return trouvee;
}

static cJSON *lire_decision(const cJSON *a, const cJSON *r, struct arret *e)
{
    const cJSON *corps = champ(r, "payload"), *accord = champ(corps, "approved"), *motif = champ(corps, "motif"), *modifies = champ(corps, "editedArgs");
    if (!strcmp(chaine(r, "status"), "cancelled"))
        return objet("accord:b arguments:c motif:s empreinte:s", false, champ(a, "arguments"), "abandon", "");
    if ((double)maintenant() >= champ(a, "expire")->valuedouble) {
        refuser(e, 410, "cette demande a expiré : abandonnez-la");
        return NULL;
    }
    if (strcmp(chaine(r, "status"), "resolved") || !cJSON_IsBool(accord) || (motif && !cJSON_IsString(motif)) || (modifies && !cJSON_IsObject(modifies))) {
        refuser(e, 422, "réponse attendue : approved, et selon le cas empreinte, motif, editedArgs");
        return NULL;
    }
    if (cJSON_IsTrue(accord) && !cJSON_IsString(champ(corps, "empreinte"))) {
        refuser(e, 422, "un accord porte l'empreinte de l'aperçu affiché");
        return NULL;
    }
    const char *texte = chaine(corps, "motif");
    char *court = strndup(texte, octets(texte, 300));
    cJSON *d = objet("accord:b arguments:c motif:s empreinte:s", cJSON_IsTrue(accord), modifies ? modifies : champ(a, "arguments"), court, chaine(corps, "empreinte"));
    free(court);
    return d;
}

static cJSON *lire_decisions(const cJSON *attente, const cJSON *resume, struct arret *e)
{
    const cJSON *a;
    cJSON_ArrayForEach(a, attente) if (!reponse_a(resume, chaine(a, "id")))
    {
        refuser(e, 422, "sans réponse : %s", chaine(a, "id"));
        return NULL;
    }
    cJSON *decisions = cJSON_CreateArray();
    cJSON_ArrayForEach(a, attente)
    {
        cJSON *d = lire_decision(a, reponse_a(resume, chaine(a, "id")), e);
        if (!d) {
            cJSON_Delete(decisions);
            return NULL;
        }
        cJSON_AddItemToArray(decisions, d);
    }
    return decisions;
}

static void *derouler(void *contexte);

struct fil *demander(const cJSON *entree, const cJSON *qui, struct arret *e)
{
    const cJSON *messages = champ(entree, "messages"), *resume = champ(entree, "resume"), *r;
    const char *run = chaine(entree, "runId");
    if (!cJSON_IsArray(messages) || !identifiant_correct(run)) {
        refuser(e, 400, "threadId, runId et messages sont obligatoires");
        return NULL;
    }
    bool correct = !resume || cJSON_IsNull(resume) || cJSON_IsArray(resume), reprendre = cJSON_GetArraySize(resume) > 0;
    cJSON_ArrayForEach(r, resume) correct = correct && cJSON_IsObject(r);
    if (!correct) {
        refuser(e, 400, "resume : une liste d'objets");
        return NULL;
    }
    if (!exiger(qui, reprendre ? "approuver" : "demander", e))
        return NULL;
    struct fil *f = trouver_fil(chaine(entree, "threadId"), true, e);
    if (!f)
        return NULL;
    struct travail *w = calloc(1, sizeof *w);
    char *texte = reprendre ? canon(resume) : NULL;
    pthread_mutex_lock(&f->verrou); /* Un seul des deux clics passera cette porte. */
    int en_attente = cJSON_GetArraySize(f->attente);
    bool deja = reprendre && !strcmp(texte, f->reprise), lancer = false; /* Le même envoi, une seconde fois : on montre l'exécution déjà lancée. */
    if (reprendre && !deja && (f->actif || !en_attente))
        refuser(e, 409, "rien à décider : une décision a déjà été prise");
    else if (reprendre && !deja)
        lancer = (w->decisions = lire_decisions(f->attente, resume, e)) != NULL;
    else if (!reprendre && (f->actif || en_attente))
        refuser(e, 409, f->actif ? "une exécution est en cours" : "une décision est attendue");
    else if (!reprendre)
        lancer = (w->question = derniere_question(messages, e)) != NULL;
    if (lancer) {
        pthread_t fil;
        if (reprendre) {
            free(f->reprise);
            f->reprise = texte;
            texte = NULL;
        }
        f->actif = true;
        atomic_store(&f->stop, false);
        lacher(f->execution);
        f->execution = nouvelle_execution();
        f->entree = f->sortie = 0;
        f->par = chaine(qui, "nom");
        w->fil = f;
        snprintf(w->run, sizeof w->run, "%s", run);
        if (pthread_create(&fil, NULL, derouler, w))
            abort();
        pthread_detach(fil);
    }
    pthread_mutex_unlock(&f->verrou);
    free(texte);
    if (!lancer)
        free(w);
    return lancer || deja ? f : NULL;
}

/* ---- Demander l'accord ---- */

/* Prend possession de la demande, et la complète. */
static cJSON *redemander(cJSON *a, const char *prevenir)
{
    char id[IDENT];
    identifiant(id);
    cJSON_DeleteItemFromObject(a, "id");
    cJSON_DeleteItemFromObject(a, "expire");
    cJSON_DeleteItemFromObject(a, "prevenir");
    cJSON_AddStringToObject(a, "id", id);
    cJSON_AddNumberToObject(a, "expire", (double)(maintenant() + delai_ms));
    cJSON_AddStringToObject(a, "prevenir", prevenir);
    return a;
}

/* La même demande, avec ce qui se passerait maintenant. Prend possession de l'aperçu. */
static cJSON *actualiser(const cJSON *a, const cJSON *arguments, cJSON *vu, const char *marque)
{
    return redemander(objet("appel:s outil:s arguments:c apercu:j empreinte:s", chaine(a, "appel"), chaine(a, "outil"), arguments, vu, marque), "La situation a changé. ");
}

static cJSON *interruption(const cJSON *a)
{
    char date[DATE];
    const cJSON *vu = champ(a, "apercu");
    struct texte message = {0};
    ajouter(&message, chaine(a, "prevenir"), strlen(chaine(a, "prevenir")));
    ajouter(&message, chaine(vu, "resume"), strlen(chaine(vu, "resume")));
    iso((long long)champ(a, "expire")->valuedouble, date);
    cJSON *schema = cJSON_Parse("{\"type\": \"object\", \"required\": [\"approved\"], \"properties\": {\"approved\": {\"type\": \"boolean\"}, \"empreinte\": {\"type\": \"string\"},"
                                "\"motif\": {\"type\": \"string\"}, \"editedArgs\": {\"type\": \"object\"}}}");
    cJSON *details = objet("ag-ui:tool-execution:s outil:s arguments:c touches:c reversible:c empreinte:s", "server", chaine(a, "outil"), champ(a, "arguments"), champ(vu, "touches"), champ(vu, "reversible"), chaine(a, "empreinte"));
    cJSON *i = objet("id:s reason:s message:s toolCallId:s responseSchema:j expiresAt:s metadata:j", chaine(a, "id"), "tool_call", message.texte, chaine(a, "appel"), schema, date, details);
    free(message.texte);
    return i;
}

/* ---- Agir. Ces fonctions rendent une nouvelle demande d'accord, ou NULL. L'arrêt dit s'il faut s'en inquiéter. ---- */

static cJSON *decision(const struct fil *f, const cJSON *a, const cJSON *d, const char *par)
{
    return objet("genre:s fil:s appel:s outil:s propose:c arguments:c accord:b motif:s par:s vu:s", "décision", f->ident, chaine(a, "appel"), chaine(a, "outil"), champ(a, "arguments"), champ(d, "arguments"),
                 cJSON_IsTrue(champ(d, "accord")), chaine(d, "motif"), par, chaine(champ(a, "apercu"), "resume"));
}

static cJSON *agir(struct fil *f, const cJSON *a, const cJSON *arguments, const cJSON *vu, struct arret *e)
{
    const char *outil = chaine(a, "outil"), *appel = chaine(a, "appel");
    cJSON *action = objet("outil:s arguments:c version:c", outil, arguments, champ(vu, "version")), *resultat, *suite = NULL;
    long code = poster("/actions", action, appel, &resultat);
    if (!code) /* Réponse perdue : la même clé rend la même réponse, sans agir deux fois. */
        code = poster("/actions", action, appel, &resultat);
    cJSON_Delete(action);
    if (!code) {
        if (noter(objet("genre:s fil:s appel:s outil:s", "inconnu", f->ident, appel, outil), e))
            refuser(e, 502, "%s : résultat inconnu, vérifiez avant de recommencer", outil);
    } else if (code == 409) {
        char marque[EMPREINTE];
        cJSON *nouveau;
        if (apercu(outil, arguments, &nouveau, marque, e))
            suite = actualiser(a, arguments, nouveau, marque);
    } else if (noter(objet("genre:s fil:s appel:s outil:s resultat:c", "résultat", f->ident, appel, outil, resultat), e)) {
        modifier(f, "actions", true, objet("outil:s issue:s", outil, code == 200 ? "faite" : "en échec"));
        if (!cJSON_Compare(arguments, champ(a, "arguments"), true))
            cJSON_AddItemToObject(resultat, "modifie_par_la_personne", cJSON_Duplicate(arguments, true));
        rendre(f, appel, resultat);
        resultat = NULL;
    }
    cJSON_Delete(resultat);
    return suite;
}

static cJSON *appliquer(struct fil *f, const cJSON *a, const cJSON *d, struct arret *e)
{
    const char *outil = chaine(a, "outil");
    const cJSON *arguments = champ(d, "arguments");
    char marque[EMPREINTE];
    cJSON *vu, *suite;
    if (!actif_ou_annule(f, e))
        return NULL;
    if (!cJSON_IsTrue(champ(d, "accord"))) {
        modifier(f, "actions", true, objet("outil:s issue:s", outil, "refusée"));
        rendre(f, chaine(a, "appel"), objet("refuse_par:s motif:s conseil:s", f->par, chaine(d, "motif"), "Rien n'a été fait. Ne reproposez pas cette action."));
        return NULL;
    }
    if (!apercu(outil, arguments, &vu, marque, e)) {
        char prevenir[500];
        if (e->genre != REFUS)
            return NULL;
        snprintf(prevenir, sizeof prevenir, "Modification impossible : %s. ", e->raison);
        e->genre = RIEN;
        return redemander(cJSON_Duplicate(a, true), prevenir);
    }
    if (strcmp(marque, chaine(d, "empreinte"))) /* La personne a dit oui à autre chose que ce qui se passerait. */
        return actualiser(a, arguments, vu, marque);
    suite = agir(f, a, arguments, vu, e);
    cJSON_Delete(vu);
    return suite;
}

static cJSON *appliquer_tout(struct fil *f, const cJSON *decisions, struct arret *e)
{
    cJSON *encore = cJSON_CreateArray();
    const cJSON *a = f->attente->child, *d;
    cJSON_ArrayForEach(d, decisions) /* D'abord écrire toutes les décisions. Ensuite agir. */
    {
        if (!noter(decision(f, a, d, f->par), e))
            return encore;
        a = a->next;
    }
    ouvrir(f, "STEP_STARTED", "STEP_FINISHED", objet("stepName:s", "décisions"));
    bool refusee = false;
    a = f->attente->child;
    cJSON_ArrayForEach(d, decisions) /* Dans l'ordre voulu par l'agent : la suite dépend peut-être du début. */
    {
        bool accord = cJSON_IsTrue(champ(d, "accord"));
        cJSON *suite = refusee && accord ? redemander(cJSON_Duplicate(a, true), "Une action prévue juste avant a été refusée. ") : appliquer(f, a, d, e);
        if (suite)
            cJSON_AddItemToArray(encore, suite);
        if (e->genre)
            return encore;
        refusee = refusee || !accord;
        a = a->next;
    }
    fermer(f);
    return encore;
}

static void lire_le_monde(struct fil *f, const char *id, const char *nom, const cJSON *arguments, struct arret *e)
{
    struct texte lecture = {0};
    const cJSON *v;
    char chemin[128];
    cJSON *resultat;
    ajouter(&lecture, nom, strlen(nom));
    cJSON_ArrayForEach(v, arguments)
    {
        char *texte = cJSON_IsString(v) ? strdup(v->valuestring) : cJSON_PrintUnformatted(v);
        ajouter(&lecture, " ", 1);
        ajouter(&lecture, texte, strlen(texte));
        free(texte);
    }
    modifier(f, "lectures", true, cJSON_CreateString(lecture.texte));
    free(lecture.texte);
    snprintf(chemin, sizeof chemin, "/outils/%s", nom);
    if (poster(chemin, arguments, NULL, &resultat))
        rendre(f, id, resultat);
    else
        tomber(e, "le monde ne répond pas");
}

/* Lit, agit selon la règle, ou rend une demande d'accord. */
static cJSON *traiter(struct fil *f, const cJSON *appel, struct arret *e)
{
    const char *nom = chaine(champ(appel, "function"), "name"), *id = chaine(appel, "id"), *raison = NULL;
    if (!actif_ou_annule(f, e))
        return NULL;
    cJSON *arguments = cJSON_ParseWithOpts(chaine(champ(appel, "function"), "arguments"), NULL, true), *vu = NULL, *suite = NULL;
    char marque[EMPREINTE];
    int agit = effet(nom);
    if (!cJSON_IsObject(arguments))
        raison = "arguments illisibles";
    else if (agit < 0)
        raison = "outil inconnu";
    else if (!agit)
        lire_le_monde(f, id, nom, arguments, e);
    else if (!apercu(nom, arguments, &vu, marque, e) && e->genre == REFUS) {
        e->genre = RIEN;
        raison = e->raison;
    }
    if (raison)
        rendre(f, id, objet("erreur:s", raison));
    if (vu) {
        cJSON *a = objet("appel:s outil:s arguments:c apercu:c empreinte:s", id, nom, arguments, vu, marque);
        if (cJSON_IsTrue(champ(vu, "reversible")) && cJSON_IsNumber(champ(vu, "touches")) && champ(vu, "touches")->valuedouble <= (double)seuil) {
            cJSON *d = objet("accord:b arguments:c motif:s", true, arguments, "réversible, personne n'est touché");
            if (noter(decision(f, a, d, "règle"), e))
                suite = agir(f, a, arguments, vu, e);
            cJSON_Delete(d);
            cJSON_Delete(a);
        } else {
            suite = redemander(a, "");
        }
    }
    cJSON_Delete(arguments);
    cJSON_Delete(vu);
    return suite;
}

/* ---- Parler au modèle ---- */

/* Ce que l'on assemble pendant qu'une réponse arrive. */
struct reponse {
    struct fil *fil;
    char ident[IDENT];
    struct texte texte, ligne;
    cJSON *appels; /* « rang » : le numéro donné par le modèle, retiré à la fin. */
    bool finie;
};

static cJSON *trouver_appel(struct reponse *r, int rang, const char *nom)
{
    cJSON *a;
    char id[IDENT];
    cJSON_ArrayForEach(a, r->appels) if (champ(a, "rang")->valueint == rang) return a;
    if (r->texte.longueur || r->appels->child)
        fermer(r->fil); /* On ferme ce qui précède avant d'ouvrir autre chose. */
    identifiant(id);
    a = objet("id:s type:s function:j rang:i", id, "function", objet("name:s arguments:s", nom, ""), (long long)rang);
    cJSON_AddItemToArray(r->appels, a);
    ouvrir(r->fil, "TOOL_CALL_START", "TOOL_CALL_END", objet("toolCallId:s toolCallName:s parentMessageId:s", id, nom, r->ident));
    return a;
}

static void lire_morceau(struct reponse *r, const cJSON *m)
{
    const cJSON *usage = champ(m, "usage"), *delta = champ(cJSON_GetArrayItem(champ(m, "choices"), 0), "delta"), *partie;
    const char *bout = chaine(delta, "content");
    if (cJSON_IsNumber(champ(usage, "prompt_tokens")) && cJSON_IsNumber(champ(usage, "completion_tokens"))) {
        r->fil->entree += (long long)champ(usage, "prompt_tokens")->valuedouble;
        r->fil->sortie += (long long)champ(usage, "completion_tokens")->valuedouble;
    }
    if (*bout) {
        if (!r->texte.longueur)
            ouvrir(r->fil, "TEXT_MESSAGE_START", "TEXT_MESSAGE_END", objet("messageId:s role:s", r->ident, "assistant"));
        ajouter(&r->texte, bout, strlen(bout));
        emettre(r->fil, "TEXT_MESSAGE_CONTENT", objet("messageId:s delta:s", r->ident, bout));
    }
    cJSON_ArrayForEach(partie, champ(delta, "tool_calls"))
    {
        const cJSON *fonction = champ(partie, "function"), *index = champ(partie, "index");
        cJSON *a = trouver_appel(r, cJSON_IsNumber(index) ? index->valueint : 0, chaine(fonction, "name")), *f = champ(a, "function");
        bout = chaine(fonction, "arguments");
        if (!*bout)
            continue;
        struct texte t = {0};
        ajouter(&t, chaine(f, "arguments"), strlen(chaine(f, "arguments")));
        ajouter(&t, bout, strlen(bout));
        cJSON_ReplaceItemInObjectCaseSensitive(f, "arguments", cJSON_CreateString(t.texte));
        free(t.texte);
        emettre(r->fil, "TOOL_CALL_ARGS", objet("toolCallId:s delta:s", chaine(a, "id"), bout));
    }
}

/* Un paquet peut couper une ligne en deux : on la recolle. Rendre faux coupe l'appel. */
static bool recevoir(void *contexte, const char *octets, size_t n)
{
    struct reponse *r = contexte;
    for (size_t i = 0; i < n && !r->finie; i++) {
        ajouter(&r->ligne, octets + i, 1);
        if (octets[i] != '\n')
            continue;
        const char *donnee = r->ligne.texte + 5;
        if (!strncmp(r->ligne.texte, "data:", 5)) {
            donnee += strspn(donnee, " ");
            r->finie = !strncmp(donnee, "[DONE]", 6);
            cJSON *m = r->finie ? NULL : cJSON_Parse(donnee);
            if (!m && !r->finie)
                return false;
            lire_morceau(r, m);
            cJSON_Delete(m);
        }
        r->ligne.longueur = 0;
    }
    return !atomic_load(&r->fil->stop);
}

static cJSON *preparer(const cJSON *messages)
{
    cJSON *tous = liste(objet("role:s content:s", "system", CONSIGNE));
    const cJSON *m;
    cJSON_ArrayForEach(m, messages)
    {
        cJSON *x = objet("role:s content:s", chaine(m, "role"), chaine(m, "content"));
        if (champ(m, "toolCallId"))
            cJSON_AddStringToObject(x, "tool_call_id", chaine(m, "toolCallId"));
        if (champ(m, "toolCalls"))
            cJSON_AddItemToObject(x, "tool_calls", cJSON_Duplicate(champ(m, "toolCalls"), true));
        cJSON_AddItemToArray(tous, x);
    }
    return objet("model:s temperature:i stream:b stream_options:j tools:c messages:j", reglage("LLM_MODEL", "modele"), 0LL, true, objet("include_usage:b", true), outils(), tous);
}

/* Relaie la réponse morceau par morceau. Rend les appels d'outils complets, ou NULL. */
static cJSON *interroger(struct fil *f, struct arret *e)
{
    struct reponse r = {.fil = f, .appels = cJSON_CreateArray()};
    char url[1024], cle[1024];
    cJSON *corps = preparer(f->messages), *a;
    identifiant(r.ident);
    snprintf(url, sizeof url, "%s/chat/completions", reglage("LLM_BASE_URL", ""));
    snprintf(cle, sizeof cle, "Authorization: Bearer %s", reglage("LLM_API_KEY", ""));
    long code = appeler(&(struct appel){.url = url, .entete = cle, .corps = corps, .secondes = 120, .flux = true, .stop = &f->stop, .recevoir = recevoir, .contexte = &r});
    cJSON_Delete(corps);
    bool complet = r.finie && actif_ou_annule(f, e);
    if (complet && (r.texte.longueur || r.appels->child))
        fermer(f);
    if (!complet) { /* Un appel coupé en deux ne sera jamais exécuté. Un texte coupé reste dans la conversation. */
        cJSON_Delete(r.appels);
        r.appels = NULL;
        if (actif_ou_annule(f, e))
            code && code != 200 ? tomber(e, "modèle : code %ld", code) : tomber(e, "réponse du modèle coupée");
    }
    cJSON_ArrayForEach(a, r.appels) cJSON_DeleteItemFromObject(a, "rang");
    bool avec_appels = r.appels && r.appels->child;
    if (r.texte.longueur || avec_appels) {
        cJSON *m = objet("id:s role:s content:s", r.ident, "assistant", r.texte.texte ? r.texte.texte : "");
        if (avec_appels)
            cJSON_AddItemToObject(m, "toolCalls", cJSON_Duplicate(r.appels, true));
        cJSON_AddItemToArray(f->messages, m);
    }
    free(r.texte.texte);
    free(r.ligne.texte);
    return r.appels;
}

/* ---- Dérouler une exécution ---- */

/* Rend les demandes d'accord, peut-être aucune. */
static cJSON *boucler(struct fil *f, const cJSON *decisions, struct arret *e)
{
    cJSON *attente = decisions ? appliquer_tout(f, decisions, e) : cJSON_CreateArray();
    for (int tour = 0; !attente->child && !e->genre; tour++) {
        if (tour == TOURS_MAX) {
            refuser(e, 500, "arrêt après %d tours", TOURS_MAX);
            break;
        }
        modifier(f, "tour", false, cJSON_CreateNumber(champ(f->etat, "tour")->valuedouble + 1));
        ouvrir(f, "STEP_STARTED", "STEP_FINISHED", objet("stepName:s", "réflexion"));
        cJSON *appels = interroger(f, e);
        const cJSON *appel;
        bool fini = !appels || !appels->child;
        if (appels)
            fermer(f);
        if (!fini)
            ouvrir(f, "STEP_STARTED", "STEP_FINISHED", objet("stepName:s", "outils"));
        cJSON_ArrayForEach(appel, appels)
        {
            cJSON *a = traiter(f, appel, e);
            if (a)
                cJSON_AddItemToArray(attente, a);
            if (e->genre)
                break;
        }
        cJSON_Delete(appels);
        if (fini)
            break;
        if (!e->genre)
            fermer(f);
    }
    return attente;
}

static void *derouler(void *contexte)
{
    struct travail *w = contexte;
    struct fil *f = w->fil;
    struct arret e = {0};
    const cJSON *a;
    if (w->question) {
        char id[IDENT];
        identifiant(id);
        cJSON_AddItemToArray(f->messages, objet("id:s role:s content:s", id, "user", w->question));
    }
    emettre(f, "RUN_STARTED", objet("threadId:s runId:s protocolVersion:s", f->ident, w->run, "1.0"));
    emettre(f, "MESSAGES_SNAPSHOT", objet("messages:c", f->messages));
    emettre(f, "STATE_SNAPSHOT", objet("snapshot:c", f->etat));
    cJSON *attente = boucler(f, w->decisions, &e), *issue = NULL;
    if (!e.genre) {
        cJSON *demandes = cJSON_CreateArray();
        cJSON_ArrayForEach(a, attente) cJSON_AddItemToArray(demandes, interruption(a));
        issue = objet("type:s", demandes->child ? "interrupt" : "success");
        if (demandes->child)
            cJSON_AddItemToObject(issue, "interrupts", demandes);
        else
            cJSON_Delete(demandes);
        cJSON_Delete(f->attente);
        f->attente = attente;
    } else { /* Rien ne doit laisser la page attendre pour toujours. */
        cJSON_Delete(attente);
        while (fermer(f))
            ;
        solder(f);
        if (atomic_load(&f->stop)) {
            issue = objet("type:s", "cancelled");
        } else {
            fprintf(stderr, "exécution en échec : %s\n", e.raison);
            emettre(f, "RUN_ERROR", objet("message:s code:s", e.genre == REFUS ? e.raison : "le modèle ou un outil ne répond pas", "execution"));
        }
    }
    if (issue) {
        cJSON *usage = objet("inputTokens:i outputTokens:i totalTokens:i", f->entree, f->sortie, f->entree + f->sortie);
        emettre(f, "RUN_FINISHED", objet("threadId:s runId:s outcome:j usage:j", f->ident, w->run, issue, liste(usage)));
    }
    ranger(f);
    cJSON_Delete(w->decisions);
    free(w->question);
    free(w);
    return NULL;
}
