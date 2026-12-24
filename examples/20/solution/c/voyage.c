/* Le voyage : le workflow, ses activités, et l'ouvrier. Le moteur est dans moteur.c.
 *
 *     voyage                        travaille sur la file « voyages »
 *     voyage rejouer histoire.json  vérifie que le code actuel sait relire cette histoire */
#define _GNU_SOURCE
#include "moteur.h"

#include <curl/curl.h>
#include <pthread.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static const char *reglage(const char *nom, const char *defaut)
{
    const char *v = getenv(nom);
    return v && *v ? v : defaut;
}

/* ---- Le workflow : la suite des décisions. Aucun appel réseau, aucune horloge, aucun hasard. ---- */

enum { SEUIL = 1000, TOURS = 6 };
static const struct reprise COURT = {5000, 4, 0}, MODELE = {60000, 4, 0};
/* Une annulation ne renonce jamais (0 essai : aucune limite) : sinon, il reste une chambre que personne n'occupera. */
static const struct reprise TENACE = {5000, 0, 300000};

/* En C, chaque appel peut rendre la main : « pas encore », « échec » ou « divergence ». On transmet aussitôt à l'appelant. */
#define ESSAYER(appel) do { enum issue i_ = (appel); if (i_ != FAIT) return i_; } while (0)

struct choix { const char *train, *hotel, *probleme; int nuits, total; };

static int prix_de(const cJSON *prix, const char *ref)
{
    const cJSON *p = champ(prix, ref);
    return cJSON_IsNumber(p) ? p->valueint : -1;
}

/* Le modèle propose. Les prix viennent du catalogue, jamais de sa réponse. */
static struct choix verifier(struct contexte *x, const char *contenu, const cJSON *prix)
{
    const char *debut = strchr(contenu, '{'), *fin = strrchr(contenu, '}');
    const cJSON *o = debut && fin > debut ? confier(x, cJSON_ParseWithLength(debut, (size_t)(fin - debut + 1))) : NULL, *n = champ(o, "nuits");
    struct choix c = {chaine(o, "train"), chaine(o, "hotel"), "proposition illisible", 0, 0};
    int train = prix_de(prix, c.train), hotel = prix_de(prix, c.hotel);
    if (train < 0 || hotel < 0 || !cJSON_IsNumber(n) || n->valuedouble != n->valueint || n->valueint < 1 || n->valueint > 30)
        return c;
    c.nuits = n->valueint;
    c.total = train + c.nuits * hotel;
    c.probleme = NULL;
    return c;
}

static enum issue outil(struct contexte *x, const cJSON *appel, cJSON *messages, cJSON *prix)
{
    const char *nom = chaine(champ(appel, "function"), "name");
    const char *quoi = !strcmp(nom, "chercher_trains") ? "trains" : !strcmp(nom, "chercher_hotels") ? "hotels" : NULL;
    const cJSON *arguments = confier(x, cJSON_Parse(chaine(champ(appel, "function"), "arguments"))), *trouves = NULL, *t;
    if (quoi && cJSON_IsString(champ(arguments, "ville")))
        ESSAYER(activite(x, "chercher", objet("quoi:s ville:s", quoi, chaine(arguments, "ville")), COURT, &trouves));
    cJSON_ArrayForEach(t, trouves) cJSON_AddItemToObject(prix, chaine(t, "ref"), cJSON_Duplicate(champ(t, "prix"), true));
    char *texte = trouves ? cJSON_PrintUnformatted(trouves) : strdup("[]");
    cJSON_AddItemToArray(messages, objet("role:s tool_call_id:c content:s", "tool", champ(appel, "id"), texte));
    free(texte);
    return FAIT;
}

/* La boucle de l'agent. Chaque appel au modèle et à un outil est une activité : aucun n'est payé deux fois. */
static enum issue preparer(struct contexte *x, const char *texte, struct choix *c)
{
    cJSON *messages = confier(x, cJSON_CreateArray()), *prix = confier(x, cJSON_CreateObject());
    x->etape = "l'agent prépare";
    cJSON_AddItemToArray(messages, objet("role:s content:s", "user", texte));
    for (int tour = 0; tour < TOURS; tour++) {
        const cJSON *reponse, *appel;
        ESSAYER(activite(x, "demander_modele", cJSON_Duplicate(messages, true), MODELE, &reponse));
        cJSON_AddItemToArray(messages, cJSON_Duplicate(reponse, true));
        if (!cJSON_GetArraySize(champ(reponse, "tool_calls"))) {
            *c = verifier(x, chaine(reponse, "content"), prix);
            return FAIT;
        }
        cJSON_ArrayForEach(appel, champ(reponse, "tool_calls")) ESSAYER(outil(x, appel, messages, prix));
    }
    c->probleme = "l'agent n'a pas conclu";
    return FAIT;
}

static cJSON *action_de(const struct contexte *x, const char *nom, cJSON *corps)
{
    struct texte cle = texte_format("%s-%s", ident_workflow(x), nom);
    cJSON *a = objet("action:s cle:s corps:j", nom, cle.o, corps);
    free(cle.o);
    return a;
}

/* La saga : trois actions, et pour chacune son contraire, noté AVANT d'agir. Un motif vide : tout est réservé. */
static enum issue reserver(struct contexte *x, const struct choix *c, char *motif, size_t place)
{
    static const char *const ETAPES[] = {"trains", "hotels", "paiements"};
    const cJSON *rien;
    enum issue i = FAIT;
    int faites = 0;
    x->etape = "réserve";
    while (i == FAIT && faites < 3) {
        const char *nom = ETAPES[faites++];
        cJSON *corps = faites == 1 ? objet("ref:s", c->train) : faites == 2 ? objet("ref:s nuits:i", c->hotel, c->nuits) : objet("montant:i", c->total);
        i = activite(x, "faire", action_de(x, nom, corps), COURT, &rien);
    }
    if (i == ECHEC) {
        snprintf(motif, place, "%s : %s", ETAPES[faites - 1], x->raison);
        x->etape = "annule";
        while (faites)
            ESSAYER(activite(x, "annuler", action_de(x, ETAPES[--faites], NULL), TENACE, &rien));
        return FAIT;
    }
    if (i == FAIT && rustine(x, "prevenir")) /* Ajouté en version 2. Les voyages commencés avant n'ont pas cette étape. */
        i = activite(x, "faire", action_de(x, "messages", objet("texte:s", "Voyage réservé")), TENACE, &rien);
    return i;
}

static enum issue voyage(struct contexte *x, cJSON **resultat)
{
    const cJSON *demande = entree_workflow(x), *limite = champ(demande, "delai_accord_s"), *decision;
    const char *etat = "réservé";
    char motif[600] = "";
    struct choix c = {0};
    ESSAYER(preparer(x, chaine(demande, "texte"), &c));
    if (c.probleme) {
        *resultat = objet("id:s etat:s motif:s total:i", ident_workflow(x), "à préciser", c.probleme, 0);
        return FAIT;
    }
    if (c.total >= SEUIL) {
        x->etape = "attend l'accord";
        ESSAYER(attendre(x, "decider", cJSON_IsNumber(limite) ? (long long)(limite->valuedouble * 1000) : 3LL * 24 * 3600 * 1000, &decision));
        if (!decision) {
            etat = "expiré";
            snprintf(motif, sizeof motif, "personne n'a répondu");
        } else if (!cJSON_IsTrue(champ(decision, "accord"))) {
            etat = "refusé";
            snprintf(motif, sizeof motif, "refus de %s", *chaine(decision, "par") ? chaine(decision, "par") : "inconnu");
        }
    }
    if (!*motif) {
        ESSAYER(reserver(x, &c, motif, sizeof motif));
        if (*motif)
            etat = "annulé";
    }
    *resultat = objet("id:s etat:s motif:s total:i", ident_workflow(x), etat, motif, c.total);
    return FAIT;
}

/* ---- Les activités : tout ce qui touche au monde. Elles peuvent échouer, attendre, et être relancées. ---- */

static const char CONSIGNE[] = "Tu prépares un déplacement professionnel. Appelle chercher_trains, puis chercher_hotels, pour la ville demandée.\n"
                               "Réponds ensuite avec un seul objet JSON, sans autre texte : {\"train\": \"référence\", \"hotel\": \"référence\", \"nuits\": nombre}";

static const char *agence(void) { return reglage("AGENCE", "http://127.0.0.1:8131"); }

static size_t recevoir(char *o, size_t un, size_t n, void *vers)
{
    ajouter(vers, o, un * n);
    return un * n;
}

/* Prend possession de l'adresse. */
static cJSON *appeler(const char *methode, struct texte url, const cJSON *corps, const char *cle, struct echec *e)
{
    CURL *c = curl_easy_init();
    char *envoi = corps ? cJSON_PrintUnformatted(corps) : NULL;
    struct texte recu = {0}, entete = texte_format("Idempotency-Key: %s", cle);
    struct curl_slist *entetes = curl_slist_append(curl_slist_append(NULL, "Content-Type: application/json"), entete.o);
    long code = 0;
    curl_easy_setopt(c, CURLOPT_URL, url.o);
    curl_easy_setopt(c, CURLOPT_CUSTOMREQUEST, methode);
    curl_easy_setopt(c, CURLOPT_HTTPHEADER, entetes);
    if (envoi)
        curl_easy_setopt(c, CURLOPT_POSTFIELDS, envoi);
    curl_easy_setopt(c, CURLOPT_TIMEOUT, 60L);
    curl_easy_setopt(c, CURLOPT_NOSIGNAL, 1L);
    curl_easy_setopt(c, CURLOPT_WRITEFUNCTION, recevoir);
    curl_easy_setopt(c, CURLOPT_WRITEDATA, &recu);
    CURLcode panne = curl_easy_perform(c);
    curl_easy_getinfo(c, CURLINFO_RESPONSE_CODE, &code);
    cJSON *lu = !panne && code < 400 ? cJSON_Parse(recu.o ? recu.o : "") : NULL;
    if (!lu && (panne || code < 400))
        snprintf(e->raison, sizeof e->raison, "%s", panne ? curl_easy_strerror(panne) : "réponse illisible");
    else if (!lu)
        snprintf(e->raison, sizeof e->raison, "code %ld", code);
    /* 429 et 5xx passeront peut-être. Le reste donnera toujours la même réponse : inutile de réessayer. */
    e->definitif = !panne && code >= 400 && code < 500 && code != 429;
    curl_easy_cleanup(c);
    curl_slist_free_all(entetes);
    free(envoi);
    free(recu.o);
    free(entete.o);
    free(url.o);
    return lu;
}

static cJSON *decrire(const char *nom, const char *aide)
{
    cJSON *parametres = cJSON_Parse("{\"type\": \"object\", \"properties\": {\"ville\": {\"type\": \"string\"}}, \"required\": [\"ville\"]}");
    return objet("type:s function:j", "function", objet("name:s description:s parameters:j", nom, aide, parametres));
}

static cJSON *demander_modele(const cJSON *messages, struct echec *e)
{
    cJSON *tous = cJSON_CreateArray(), *outils = cJSON_CreateArray();
    const cJSON *m;
    cJSON_AddItemToArray(tous, objet("role:s content:s", "system", CONSIGNE));
    cJSON_ArrayForEach(m, messages) cJSON_AddItemToArray(tous, cJSON_Duplicate(m, true));
    cJSON_AddItemToArray(outils, decrire("chercher_trains", "Trains vers une ville"));
    cJSON_AddItemToArray(outils, decrire("chercher_hotels", "Hôtels d'une ville"));
    cJSON *corps = objet("model:s messages:j tools:j temperature:i", reglage("MODELE", "factice"), tous, outils, 0);
    const char *base = getenv("MODELE_URL");
    cJSON *lu = appeler("POST", texte_format("%s%s/chat/completions", base ? base : agence(), base ? "" : "/v1"), corps, "", e);
    cJSON *message = cJSON_Duplicate(champ(cJSON_GetArrayItem(champ(lu, "choices"), 0), "message"), true);
    if (lu && !message)
        snprintf(e->raison, sizeof e->raison, "réponse du modèle illisible");
    cJSON_Delete(lu);
    cJSON_Delete(corps);
    return message;
}

static cJSON *chercher(const cJSON *r, struct echec *e)
{
    char *ville = curl_easy_escape(NULL, chaine(r, "ville"), 0);
    struct texte url = texte_format("%s/catalogue/%s/%s", agence(), chaine(r, "quoi"), ville);
    curl_free(ville);
    return appeler("GET", url, NULL, "", e);
}

static cJSON *faire(const cJSON *a, struct echec *e)
{
    return appeler("POST", texte_format("%s/%s", agence(), chaine(a, "action")), champ(a, "corps"), chaine(a, "cle"), e);
}

static cJSON *annuler(const cJSON *a, struct echec *e)
{
    return appeler("DELETE", texte_format("%s/%s/%s", agence(), chaine(a, "action"), chaine(a, "cle")), NULL, chaine(a, "cle"), e);
}

/* ---- L'ouvrier ---- */

static const struct activite_connue ACTIONS[] = {{"demander_modele", demander_modele}, {"chercher", chercher}, {"faire", faire}, {"annuler", annuler}, {NULL, NULL}};
static struct ouvrier ouvrier = {.file = "voyages", .type = "Voyage", .workflow = voyage, .actions = ACTIONS};

static void *decideur(void *rien) { return tourner(&ouvrier, true), rien; }
static void *acteur(void *rien) { return tourner(&ouvrier, false), rien; }

int main(int n, char **a)
{
    pthread_t fil;
    if (n == 3 && !strcmp(a[1], "rejouer")) {
        bool bon = rejouer(a[2], voyage);
        puts(bon ? "histoire relue sans écart" : "écart");
        return !bon;
    }
    curl_global_init(CURL_GLOBAL_DEFAULT);
    ouvrier.adresse = reglage("TEMPORAL_ADDRESS", "127.0.0.1:7233");
    for (int i = 0; i < 12; i++) /* Deux décident, dix agissent. */
        if (pthread_create(&fil, NULL, i < 2 ? decideur : acteur, NULL))
            return 1;
    puts("prêt");
    fflush(stdout);
    pthread_join(fil, NULL);
}
