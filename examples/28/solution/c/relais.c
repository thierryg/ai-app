// Le relais d'un assistant documentaire : des versions scellées, un canari, des gardes, un journal que l'on peut rejouer.
// Une ligne JSON entre, une ligne JSON sort : question, retour, rejouer, canari, promouvoir, revenir, etat.
//
// Mémoire : ce qui dure tout le programme (versions, traces) n'est libéré qu'à la fin. Le reste l'est par la fonction qui l'a demandé.
#include <cjson/cJSON.h>
#include <curl/curl.h>
#include <dirent.h>
#include <errno.h>
#include <openssl/sha.h>
#include <stdarg.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

enum { EMPREINTE = 65, NOM = 13 };

typedef struct {
    char *texte;
    size_t n;
} tampon;

typedef struct {
    char id[NOM];
    cJSON *pieces, *parametres, *gardes, *index;                   // index : tableau de {id, texte}
    int n, rates;                                                  // Mesure de la période en cours.
    int demandes, gardees, mauvais, pannes, inattendus;
    double jetons;
    bool vue;
} version;

static struct {
    version *v;
    int n;
} VERSIONS;
static cJSON *ETAT, *TRACES;
static const char *CHEMIN, *JOURNAL, *LLM;
static int MINIMUM = 20;
static double MARGE = 0.1;
static char MOTIF[160];                                            // Pourquoi le dernier ordre a été refusé.

static void abandonner(const char *format, ...)
{
    va_list a;
    va_start(a, format);
    fputs("démarrage refusé : ", stderr);
    vfprintf(stderr, format, a);
    fputc('\n', stderr);
    va_end(a);
    exit(2);
}

static cJSON *refus(const char *format, ...)
{
    va_list a;
    va_start(a, format);
    vsnprintf(MOTIF, sizeof MOTIF, format, a);
    va_end(a);
    return NULL;
}

static void ajouter(tampon *t, const char *texte, size_t n)
{
    char *plus = realloc(t->texte, t->n + n + 1);
    if (!plus)
        abort();
    memcpy(plus + t->n, texte, n);
    t->texte = plus, t->n += n, plus[t->n] = 0;
}

static void ecrire(tampon *t, const char *format, ...)
{
    va_list a;
    char *s;
    va_start(a, format);
    const int n = vasprintf(&s, format, a);
    va_end(a);
    if (n < 0)
        abort();
    ajouter(t, s, (size_t)n);
    free(s);
}

static char *lire(const char *chemin)
{
    FILE *f = fopen(chemin, "rb");
    if (!f)
        return NULL;
    tampon t = {0};
    char bloc[4096];
    ajouter(&t, "", 0);
    for (size_t n; (n = fread(bloc, 1, sizeof bloc, f));)
        ajouter(&t, bloc, n);
    fclose(f);
    return t.texte;
}

static const char *texte(const cJSON *o, const char *cle) { return cJSON_GetStringValue(cJSON_GetObjectItemCaseSensitive(o, cle)); }

static void poser(cJSON *o, const char *cle, const char *valeur)
{
    cJSON *x = valeur ? cJSON_CreateString(valeur) : cJSON_CreateNull();
    if (!cJSON_ReplaceItemInObjectCaseSensitive(o, cle, x)) {
        cJSON_AddItemToObject(o, cle, x);
    }
}

static void empreinte(const char *s, char sortie[EMPREINTE])
{
    unsigned char h[SHA256_DIGEST_LENGTH];
    SHA256((const unsigned char *)s, strlen(s), h);
    for (int i = 0; i < SHA256_DIGEST_LENGTH; i++)
        sprintf(sortie + 2 * i, "%02x", h[i]);
}

/// Une version est la somme de ses pièces : changer un octet de l'une change le nom de l'ensemble.
static bool identifiant(const cJSON *pieces, char sortie[EMPREINTE])
{
    static const char *const PIECES[] = {"prompt", "modele", "parametres", "index", "gardes", "jeu"};
    tampon t = {0};
    for (size_t i = 0; i < sizeof PIECES / sizeof *PIECES; i++) {
        const char *p = texte(pieces, PIECES[i]);
        if (!p) {
            free(t.texte);
            return false;
        }
        empreinte(p, sortie);
        ecrire(&t, "%s\n%s\n", PIECES[i], sortie);
    }
    empreinte(t.texte, sortie);
    sortie[NOM - 1] = 0;
    free(t.texte);
    return true;
}

static uint32_t fnv(const char *s)
{
    uint32_t h = 2166136261u;
    for (; *s; s++)
        h = (h ^ (unsigned char)*s) * 16777619u;
    return h;
}

/// A à Z seulement : tolower dépend de la langue du système.
static char *minuscules(const char *s)
{
    char *m = strdup(s);
    if (!m)
        abort();
    for (char *c = m; *c; c++)
        if (*c >= 'A' && *c <= 'Z')
            *c += 32;
    return m;
}

static bool de_mot(unsigned char c) { return c >= 128 || (c >= 'a' && c <= 'z') || (c >= '0' && c <= '9'); }

/// Avance au prochain mot d'au moins quatre octets. Rend sa longueur, ou 0.
static size_t mot_suivant(const char **s)
{
    for (;;) {
        while (**s && !de_mot((unsigned char)**s))
            ++*s;
        size_t n = 0;
        while ((*s)[n] && de_mot((unsigned char)(*s)[n]))
            n++;
        if (n >= 4 || !n)
            return n;
        *s += n;
    }
}

static bool a_le_mot(const char *s, const char *mot, size_t n)
{
    for (size_t k; (k = mot_suivant(&s)); s += k)
        if (k == n && !memcmp(s, mot, n))
            return true;
    return false;
}

/// Combien de mots différents de la question sont dans le texte ? Les deux sont déjà en minuscules.
static int note(const char *question, const char *passage)
{
    int total = 0;
    const char *s = question;
    for (size_t n; (n = mot_suivant(&s)); s += n) {
        const char *avant = question;
        bool deja = false;
        for (size_t k; avant < s && (k = mot_suivant(&avant)) && avant < s; avant += k)
            deja |= k == n && !memcmp(avant, s, n);
        total += !deja && a_le_mot(passage, s, n);
    }
    return total;
}

static bool contient(const char *s, const cJSON *interdits)
{
    char *bas = minuscules(s);
    bool trouve = false;
    const cJSON *x;
    cJSON_ArrayForEach(x, interdits) trouve |= strstr(bas, x->valuestring) != NULL;
    free(bas);
    return trouve;
}

static version *trouver(const char *id)
{
    for (int i = 0; id && i < VERSIONS.n; i++)
        if (!strcmp(VERSIONS.v[i].id, id))
            return &VERSIONS.v[i];
    return NULL;
}

/// Lit un texte de lignes JSON. Rend un tableau, ou NULL si une ligne est abîmée.
static cJSON *lire_lignes(const char *s)
{
    cJSON *tableau = cJSON_CreateArray();
    while (*s) {
        const size_t n = strcspn(s, "\n");
        if (strspn(s, " \t\r") < n) {
            cJSON *x = cJSON_ParseWithLength(s, n);
            if (!x) {
                cJSON_Delete(tableau);
                return NULL;
            }
            cJSON_AddItemToArray(tableau, x);
        }
        s += n + (s[n] == '\n');
    }
    return tableau;
}

static void ouvrir(const char *dossier, const char *fichier)
{
    char *chemin, calcule[EMPREINTE];
    if (asprintf(&chemin, "%s/%s", dossier, fichier) < 0)
        abort();
    char *brut = lire(chemin);
    cJSON *s = brut ? cJSON_Parse(brut) : NULL;
    free(brut);
    free(chemin);
    const char *id = texte(s, "id");
    cJSON *pieces = cJSON_DetachItemFromObjectCaseSensitive(s, "pieces");
    if (!id || strlen(id) != NOM - 1 || strncmp(id, fichier, NOM - 1) || !identifiant(pieces, calcule) || strcmp(calcule, id))
        abandonner("%s : la version a été modifiée après avoir été scellée", fichier);
    version v = {.pieces = pieces, .parametres = cJSON_Parse(texte(pieces, "parametres")), .gardes = cJSON_Parse(texte(pieces, "gardes")), .index = lire_lignes(texte(pieces, "index"))};
    memcpy(v.id, id, NOM);
    cJSON_Delete(s);
    if (!v.parametres || !v.gardes || !v.index)
        abandonner("%s : une pièce est illisible", fichier);
    cJSON *p;
    cJSON_ArrayForEach(p, v.index)
    {
        if (!texte(p, "id") || !texte(p, "texte"))
            abandonner("%s : index illisible", fichier);
        char *bas = minuscules(texte(p, "texte"));                 // Préparé une fois, lu à chaque question.
        cJSON_AddStringToObject(p, "bas", bas);
        free(bas);
    }
    VERSIONS.v = realloc(VERSIONS.v, (size_t)(VERSIONS.n + 1) * sizeof v);
    if (!VERSIONS.v)
        abort();
    VERSIONS.v[VERSIONS.n++] = v;
}

// --- Les versions en service ---

static cJSON *enregistrer(void)
{
    for (int i = 0; i < VERSIONS.n; i++)                           // Une nouvelle comparaison commence.
        VERSIONS.v[i].n = VERSIONS.v[i].rates = 0;
    char *provisoire, *brut = cJSON_PrintUnformatted(ETAT);
    if (asprintf(&provisoire, "%s.tmp", CHEMIN) < 0)
        abort();
    FILE *f = fopen(provisoire, "w");
    if (!f || fprintf(f, "%s\n", brut) < 0 || fclose(f) || rename(provisoire, CHEMIN)) {
        perror("état impossible à écrire");
        exit(1);
    }
    free(provisoire);
    cJSON_free(brut);
    return cJSON_Duplicate(ETAT, true);
}

static cJSON *changer(const char *canari, int part)
{
    poser(ETAT, "canari", canari);
    cJSON_ReplaceItemInObjectCaseSensitive(ETAT, "part", cJSON_CreateNumber(part));
    return enregistrer();
}

/// Met une version en service et garde l'ancienne sous la main.
static cJSON *installer(const char *nouvelle)
{
    char *n = strdup(nouvelle), *ancienne = strdup(texte(ETAT, "stable"));
    poser(ETAT, "stable", n);
    poser(ETAT, "precedente", ancienne);
    free(n);
    free(ancienne);
    return changer(NULL, 0);
}

/// La même personne reste du même côté. Augmenter la part ne fait qu'ajouter des personnes.
static version *choisir(const char *utilisateur)
{
    const char *canari = texte(ETAT, "canari");
    const int part = cJSON_GetObjectItemCaseSensitive(ETAT, "part")->valueint;
    return trouver(canari && (int)(fnv(utilisateur) % 100) < part ? canari : texte(ETAT, "stable"));
}

/// Le canari échoue-t-il nettement plus que la version stable, pendant la même période ?
static cJSON *signaler(cJSON *r)
{
    const version *c = trouver(texte(ETAT, "canari")), *s = trouver(texte(ETAT, "stable"));
    if (!c || c->n < MINIMUM || !s->n || (double)c->rates / c->n <= (double)s->rates / s->n + MARGE)
        return r;
    char *evenement;
    if (asprintf(&evenement, "retour arrière : %s échoue %d fois sur %d, %s %d fois sur %d", c->id, c->rates, c->n, s->id, s->rates, s->n) < 0)
        abort();
    cJSON_AddStringToObject(r, "evenement", evenement);
    free(evenement);
    cJSON_Delete(changer(NULL, 0));
    return r;
}

// --- Une question ---

/// Tout ce qui part vers le modèle, reconstruit à l'identique depuis la version et la question.
static char *preparer(const version *v, const char *question, cJSON *passages)
{
    char *q = minuscules(question);
    const int n = cJSON_GetArraySize(v->index), garder = cJSON_GetObjectItemCaseSensitive(v->parametres, "passages")->valueint;
    int *notes = calloc((size_t)n + 1, sizeof *notes), i = 0;
    tampon t = {0};
    const cJSON *p;
    cJSON_ArrayForEach(p, v->index) notes[i++] = note(q, texte(p, "bas"));
    ecrire(&t, "Passages :\n");
    for (int k = 0; k < garder; k++) {
        int meilleur = 0;
        for (i = 1; i < n; i++)
            if (notes[i] > notes[meilleur])                        // « > » : à égalité, l'ordre de l'index.
                meilleur = i;
        if (!n || !notes[meilleur])
            break;
        notes[meilleur] = 0;
        p = cJSON_GetArrayItem(v->index, meilleur);
        ecrire(&t, "[%s] %s\n", texte(p, "id"), texte(p, "texte"));
        cJSON_AddItemToArray(passages, cJSON_CreateString(texte(p, "id")));
    }
    ecrire(&t, "\nQuestion : %s", question);
    free(notes);
    free(q);
    return t.texte;
}

static void empreinte_demande(const version *v, const char *message, char sortie[EMPREINTE])
{
    tampon t = {0};
    ecrire(&t, "%s\n%s", texte(v->pieces, "prompt"), message);
    empreinte(t.texte, sortie);
    free(t.texte);
}

static size_t recevoir(char *octets, size_t un, size_t n, void *ou)
{
    ajouter(ou, octets, un * n);
    return un * n;
}

static void dire(cJSON *messages, const char *role, const char *contenu)
{
    cJSON *m = cJSON_CreateObject();
    cJSON_AddStringToObject(m, "role", role);
    cJSON_AddStringToObject(m, "content", contenu);
    cJSON_AddItemToArray(messages, m);
}

/// Rend la réponse du fournisseur, déjà contrôlée, ou NULL.
static cJSON *appeler(const version *v, const char *message)
{
    cJSON *corps = cJSON_CreateObject();
    cJSON_AddStringToObject(corps, "model", texte(v->pieces, "modele"));
    for (const char *const *c = (const char *const[]){"temperature", "max_tokens", NULL}; *c; c++)
        cJSON_AddItemToObject(corps, *c, cJSON_Duplicate(cJSON_GetObjectItemCaseSensitive(v->parametres, *c), false));
    cJSON *messages = cJSON_AddArrayToObject(corps, "messages");
    dire(messages, "system", texte(v->pieces, "prompt"));
    dire(messages, "user", message);
    char *envoi = cJSON_PrintUnformatted(corps);
    cJSON_Delete(corps);

    tampon adresse = {0}, recu = {0};
    ecrire(&adresse, "%s%schat/completions", LLM, LLM[strlen(LLM) - 1] == '/' ? "" : "/");
    ajouter(&recu, "", 0);
    CURL *client = curl_easy_init();
    struct curl_slist *entetes = curl_slist_append(NULL, "Content-Type: application/json");
    curl_easy_setopt(client, CURLOPT_URL, adresse.texte);
    curl_easy_setopt(client, CURLOPT_HTTPHEADER, entetes);
    curl_easy_setopt(client, CURLOPT_POSTFIELDS, envoi);
    curl_easy_setopt(client, CURLOPT_TIMEOUT, 60L);
    curl_easy_setopt(client, CURLOPT_FAILONERROR, 1L);
    curl_easy_setopt(client, CURLOPT_WRITEFUNCTION, recevoir);
    curl_easy_setopt(client, CURLOPT_WRITEDATA, &recu);
    const CURLcode issue = curl_easy_perform(client);
    curl_slist_free_all(entetes);
    curl_easy_cleanup(client);
    cJSON_free(envoi);
    free(adresse.texte);

    cJSON *d = issue == CURLE_OK ? cJSON_Parse(recu.texte) : NULL, *r = NULL;
    free(recu.texte);
    const cJSON *usage = cJSON_GetObjectItemCaseSensitive(d, "usage");
    const cJSON *lus = cJSON_GetObjectItemCaseSensitive(usage, "prompt_tokens"), *ecrits = cJSON_GetObjectItemCaseSensitive(usage, "completion_tokens");
    const char *contenu = texte(cJSON_GetObjectItemCaseSensitive(cJSON_GetArrayItem(cJSON_GetObjectItemCaseSensitive(d, "choices"), 0), "message"), "content");
    if (contenu && texte(d, "model") && cJSON_IsNumber(lus) && cJSON_IsNumber(ecrits)) {
        r = cJSON_CreateObject();
        cJSON_AddStringToObject(r, "texte", contenu);
        cJSON_AddStringToObject(r, "modele", texte(d, "model"));
        cJSON_AddNumberToObject(r, "jetons", lus->valuedouble + ecrits->valuedouble);
    }
    cJSON_Delete(d);
    return r;
}

/// Longueur en octets des n premiers caractères. On compte les octets qui ne continuent pas une lettre UTF-8.
static size_t premiers(const char *s, int n)
{
    size_t i = 0;
    for (int vus = 0; s[i]; i++)
        if ((s[i] & 0xC0) != 0x80 && vus++ == n)
            break;
    return i;
}

static void consigner(const cJSON *e)
{
    char *brut = cJSON_PrintUnformatted(e);
    FILE *f = fopen(JOURNAL, "a");
    if (!f || fprintf(f, "%s\n", brut) < 0 || fclose(f)) {
        perror("journal impossible à écrire");
        exit(1);
    }
    cJSON_free(brut);
}

static cJSON *repondre(const char *question, const char *utilisateur)
{
    version *v = choisir(utilisateur);
    char nom[24], personne[9], demande[EMPREINTE] = "";
    snprintf(nom, sizeof nom, "t%d", cJSON_GetArraySize(TRACES) + 1);
    snprintf(personne, sizeof personne, "%08x", fnv(utilisateur));
    char *q = strdup(question), *message = NULL;
    const size_t fin = premiers(question, cJSON_GetObjectItemCaseSensitive(v->gardes, "longueur_max")->valueint);
    const char *garde = NULL;
    cJSON *passages = cJSON_CreateArray(), *sources = cJSON_CreateArray(), *r = NULL;
    if (question[fin])
        garde = "entree : trop longue", q[fin] = 0;
    else if (contient(question, cJSON_GetObjectItemCaseSensitive(v->gardes, "entree")))
        garde = "entree : interdite";
    else {
        message = preparer(v, question, passages);
        if (!cJSON_GetArraySize(passages))
            garde = "entree : aucun passage";
        else {
            empreinte_demande(v, message, demande);
            if (!(r = appeler(v, message)))
                garde = "panne";
        }
    }
    const char *brut = texte(r, "texte");
    if (brut) {
        const cJSON *i;
        cJSON_ArrayForEach(i, passages)
        {
            tampon t = {0};
            ecrire(&t, "[%s]", i->valuestring);
            if (strstr(brut, t.texte))
                cJSON_AddItemToArray(sources, cJSON_CreateString(i->valuestring));
            free(t.texte);
        }
        if (contient(brut, cJSON_GetObjectItemCaseSensitive(v->gardes, "sortie")))
            garde = "sortie : interdite";
        else if (cJSON_IsTrue(cJSON_GetObjectItemCaseSensitive(v->gardes, "source")) && !cJSON_GetArraySize(sources))
            garde = "sortie : sans source";
    }
    const double jetons = r ? cJSON_GetObjectItemCaseSensitive(r, "jetons")->valuedouble : 0;

    cJSON *e = cJSON_CreateObject();
    poser(e, "trace", nom), poser(e, "version", v->id), poser(e, "personne", personne), poser(e, "question", q);
    cJSON_AddItemToObject(e, "passages", passages);
    poser(e, "demande", *demande ? demande : NULL), poser(e, "brut", brut), poser(e, "modele", texte(r, "modele"));
    cJSON_AddNumberToObject(e, "jetons", jetons);
    poser(e, "garde", garde);
    consigner(e);
    cJSON_AddItemToArray(TRACES, e);

    const bool panne = garde && !strcmp(garde, "panne");
    v->vue = true, v->demandes++, v->jetons += jetons, v->pannes += panne, v->gardees += garde && !panne;
    v->n++, v->rates += panne || (garde && !strncmp(garde, "sortie", 6));
    cJSON *o = cJSON_CreateObject();
    poser(o, "trace", nom), poser(o, "version", v->id), poser(o, "reponse", garde ? texte(v->gardes, "repli") : brut);
    cJSON_AddItemToObject(o, "sources", garde ? cJSON_CreateArray() : cJSON_Duplicate(sources, true));
    poser(o, "garde", garde);
    if (r && strcmp(texte(r, "modele"), texte(v->pieces, "modele"))) {
        tampon t = {0};
        ecrire(&t, "modèle inattendu : %s au lieu de %s", texte(r, "modele"), texte(v->pieces, "modele"));
        poser(o, "alerte", t.texte);
        free(t.texte);
        v->inattendus++;
    }
    cJSON_Delete(sources);
    cJSON_Delete(r);
    free(message);
    free(q);
    return signaler(o);
}

// --- Les autres ordres ---

static cJSON *trace(const char *t)
{
    cJSON *e;
    cJSON_ArrayForEach(e, TRACES) if (!strcmp(texte(e, "trace"), t)) return e;
    return refus("trace inconnue");
}

static cJSON *noter(const char *t, const char *avis)
{
    cJSON *e = trace(t);
    if (!e)
        return NULL;
    if (!avis || (strcmp(avis, "bon") && strcmp(avis, "mauvais")))
        return refus("avis : bon ou mauvais");
    if (texte(e, "avis"))
        return refus("trace déjà notée");
    poser(e, "avis", avis);                                        // En mémoire seulement : le journal ne se réécrit pas.
    version *v = trouver(texte(e, "version"));
    if (v && !strcmp(avis, "mauvais")) {
        v->vue = true, v->mauvais++;
        v->rates += !texte(e, "garde");                            // Une réponse déjà comptée en échec ne l'est pas deux fois.
    }
    cJSON *o = cJSON_CreateObject();
    poser(o, "note", t), poser(o, "avis", avis);
    return signaler(o);
}

static cJSON *rejouer(const char *t)
{
    const cJSON *e = trace(t);
    if (!e)
        return NULL;
    if (!texte(e, "demande"))
        return refus("aucun appel au modèle à rejouer");
    const version *v = trouver(texte(e, "version"));
    if (!v)
        return refus("version %s introuvable", texte(e, "version"));
    cJSON *passages = cJSON_CreateArray();
    char *message = preparer(v, texte(e, "question"), passages), demande[EMPREINTE];
    empreinte_demande(v, message, demande);
    cJSON *r = appeler(v, message), *o = NULL;
    if (r) {
        const char *avant = texte(e, "brut"), *apres = texte(r, "texte");
        o = cJSON_CreateObject();
        poser(o, "rejeu", t), poser(o, "version", v->id);
        cJSON_AddBoolToObject(o, "meme_demande", cJSON_Compare(passages, cJSON_GetObjectItemCaseSensitive(e, "passages"), true) && !strcmp(demande, texte(e, "demande")));
        cJSON_AddBoolToObject(o, "meme_modele", texte(e, "modele") && !strcmp(texte(r, "modele"), texte(e, "modele")));
        cJSON_AddBoolToObject(o, "meme_reponse", avant && !strcmp(apres, avant));
        poser(o, "avant", avant), poser(o, "apres", apres);
    }
    cJSON_Delete(r);
    cJSON_Delete(passages);
    free(message);
    return o ? o : refus("panne");
}

static cJSON *decrire(void)
{
    cJSON *o = cJSON_CreateObject();
    poser(o, "stable", texte(ETAT, "stable")), poser(o, "canari", texte(ETAT, "canari"));
    cJSON_AddItemToObject(o, "part", cJSON_Duplicate(cJSON_GetObjectItemCaseSensitive(ETAT, "part"), false));
    cJSON *tous = cJSON_AddObjectToObject(o, "versions");
    for (int i = 0; i < VERSIONS.n; i++) {
        const version *v = &VERSIONS.v[i];
        if (!v->vue)
            continue;
        cJSON *c = cJSON_AddObjectToObject(tous, v->id);
        cJSON_AddNumberToObject(c, "demandes", v->demandes);
        cJSON_AddNumberToObject(c, "gardes", v->gardees);
        cJSON_AddNumberToObject(c, "mauvais", v->mauvais);
        cJSON_AddNumberToObject(c, "pannes", v->pannes);
        cJSON_AddNumberToObject(c, "modele_inattendu", v->inattendus);
        cJSON_AddNumberToObject(c, "jetons", v->jetons);
    }
    return o;
}

static cJSON *ordre(const cJSON *o)
{
    const char *question = texte(o, "question"), *utilisateur = texte(o, "utilisateur"), *t;
    if (question && utilisateur && question[strspn(question, " \t\r\n")])
        return repondre(question, utilisateur);
    if ((t = texte(o, "retour")))
        return noter(t, texte(o, "avis"));
    if ((t = texte(o, "rejouer")))
        return rejouer(t);
    if ((t = texte(o, "canari"))) {
        const cJSON *part = cJSON_GetObjectItemCaseSensitive(o, "part");
        if (!trouver(t))
            return refus("version inconnue");
        if (!strcmp(t, texte(ETAT, "stable")))
            return refus("cette version est déjà en service");
        if (!cJSON_IsNumber(part) || part->valuedouble != part->valueint || part->valueint < 1 || part->valueint > 99)
            return refus("part : de 1 à 99");
        return changer(t, part->valueint);
    }
    const char *canari = texte(ETAT, "canari"), *precedente = texte(ETAT, "precedente");
    if (cJSON_IsTrue(cJSON_GetObjectItemCaseSensitive(o, "promouvoir")))
        return canari ? installer(canari) : refus("aucun canari");
    if (cJSON_IsTrue(cJSON_GetObjectItemCaseSensitive(o, "revenir")))
        return canari ? changer(NULL, 0) : precedente ? installer(precedente) : refus("aucune version précédente");
    if (cJSON_IsTrue(cJSON_GetObjectItemCaseSensitive(o, "etat")))
        return decrire();
    return refus("ordre inconnu");
}

static const char *exiger(const char *nom)
{
    const char *v = getenv(nom);
    if (!v || !*v)
        abandonner("%s manque", nom);
    return v;
}

static void demarrer(void)
{
    const char *dossier = exiger("VERSIONS"), *x;
    CHEMIN = exiger("ETAT"), JOURNAL = exiger("JOURNAL"), LLM = exiger("LLM_BASE_URL");
    if ((x = getenv("MINIMUM")))
        MINIMUM = atoi(x);
    if ((x = getenv("MARGE")))
        MARGE = strtod(x, NULL);
    DIR *d = opendir(dossier);
    if (!d)
        abandonner("%s : %s", dossier, strerror(errno));
    for (struct dirent *f; (f = readdir(d));) {
        const size_t n = strlen(f->d_name);
        if (n > 5 && !strcmp(f->d_name + n - 5, ".json"))
            ouvrir(dossier, f->d_name);
    }
    closedir(d);
    char *brut = lire(CHEMIN);
    ETAT = brut ? cJSON_Parse(brut) : NULL;
    free(brut);
    if (!texte(ETAT, "stable") || !cJSON_IsNumber(cJSON_GetObjectItemCaseSensitive(ETAT, "part")))
        abandonner("état illisible");
    for (const char *const *c = (const char *const[]){"stable", "canari", NULL}; *c; c++)
        if (texte(ETAT, *c) && !trouver(texte(ETAT, *c)))
            abandonner("version %s introuvable", texte(ETAT, *c));
    brut = lire(JOURNAL);
    TRACES = brut ? lire_lignes(brut) : cJSON_CreateArray();
    free(brut);
    const cJSON *e;
    cJSON_ArrayForEach(e, TRACES) if (!texte(e, "trace") || !texte(e, "version") || !texte(e, "question")) abandonner("journal illisible");
    if (!TRACES)
        abandonner("journal illisible");
}

int main(void)
{
    curl_global_init(CURL_GLOBAL_DEFAULT);
    demarrer();
    char *ligne = NULL;
    size_t place = 0;
    for (ssize_t n; (n = getline(&ligne, &place, stdin)) > 0;) {
        cJSON *o = cJSON_ParseWithLength(ligne, (size_t)n), *r = o ? ordre(o) : refus("json");
        if (!r) {
            r = cJSON_CreateObject();
            cJSON_AddStringToObject(r, "erreur", MOTIF);
        }
        char *brut = cJSON_PrintUnformatted(r);
        puts(brut);
        fflush(stdout);
        cJSON_free(brut);
        cJSON_Delete(r);
        cJSON_Delete(o);
    }
    free(ligne);
    for (int i = 0; i < VERSIONS.n; i++) {
        version *v = &VERSIONS.v[i];
        cJSON_Delete(v->pieces), cJSON_Delete(v->parametres), cJSON_Delete(v->gardes), cJSON_Delete(v->index);
    }
    free(VERSIONS.v);
    cJSON_Delete(ETAT), cJSON_Delete(TRACES);
    curl_global_cleanup();
}
