/* Ingestion documentaire rejouable. La sortie est une fonction de l'entrée : mêmes octets, même résultat.
 *
 *   ./ingerer dossier <sortie> <entrée>...
 *   ./ingerer messages <sortie>              un message JSON par ligne sur l'entrée standard */
#define _GNU_SOURCE
#include <cjson/cJSON.h>
#include <ctype.h>
#include <dirent.h>
#include <errno.h>
#include <locale.h>
#include <openssl/evp.h>
#include <regex.h>
#include <stdarg.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>
#include <wchar.h>
#include <wctype.h>

#define NOMBRE(tableau) (sizeof(tableau) / sizeof *(tableau))

static const char CHAINE[] = "1"; /* À changer dès qu'une règle change : le lignage indique alors ce qui est à refaire. */
enum { MOTS_MIN = 20, HEXA = 65, TAILLE_BARDEAU = 5 };
static const double SEUIL = 0.8;

static _Noreturn void arreter(const char *raison, const char *objet)
{
    fprintf(stderr, "erreur : %s %s\n", raison, objet);
    exit(1);
}

static void *obtenir(void *ancien, size_t taille)
{
    void *memoire = realloc(ancien, taille ? taille : 1);
    if (!memoire)
        arreter("mémoire insuffisante", "");
    return memoire;
}

/* Un texte en mémoire, sous forme de fichier : fprintf et fputwc l'agrandissent tout seuls. */
#define FLUX(nom, texte, taille) FILE *nom = open_memstream(&(texte), &(taille))
#define FLUX_LARGE(nom, texte, taille) FILE *nom = open_wmemstream(&(texte), &(taille))

static void empreinte(const void *octets, size_t longueur, char hexa[HEXA])
{
    unsigned char resume[EVP_MAX_MD_SIZE];
    EVP_Digest(octets, longueur, resume, NULL, EVP_sha256(), NULL);
    for (int i = 0; i < 32; i++)
        sprintf(hexa + 2 * i, "%02x", resume[i]);
}

/* --- Des octets au texte propre ---
 * Le texte est traité en wchar_t : sous Linux, une case contient un point de code entier. « é » y est une seule case. */

/* Les 32 codes que Windows-1252 ajoute à Latin-1. Cinq ne sont pas attribués. */
static const wchar_t CP1252[32] = {0x20AC, 0xFFFD, 0x201A, 0x0192, 0x201E, 0x2026, 0x2020, 0x2021, 0x02C6, 0x2030, 0x0160, 0x2039, 0x0152, 0xFFFD, 0x017D, 0xFFFD,
                                   0xFFFD, 0x2018, 0x2019, 0x201C, 0x201D, 0x2022, 0x2013, 0x2014, 0x02DC, 0x2122, 0x0161, 0x203A, 0x0153, 0xFFFD, 0x017E, 0x0178};

/* NULL si les octets ne sont pas de l'UTF-8 : suite trop longue, demi-codet et code trop grand compris. */
static wchar_t *depuis_utf8(const unsigned char *o, size_t n)
{
    wchar_t *texte = obtenir(NULL, (n + 1) * sizeof *texte);
    size_t l = 0;
    for (size_t i = 0; i < n;) {
        int suite = o[i] < 0x80 ? 0 : o[i] >= 0xC2 && o[i] <= 0xDF ? 1 : o[i] >= 0xE0 && o[i] <= 0xEF ? 2 : o[i] >= 0xF0 && o[i] <= 0xF4 ? 3 : -1;
        bool bon = suite >= 0 && i + (size_t)suite < n;
        uint32_t code = suite > 0 ? o[i] & (0x3Fu >> suite) : o[i];
        for (int k = 1; bon && k <= suite; k++) {
            bon = (o[i + (size_t)k] & 0xC0) == 0x80;
            code = code << 6 | (o[i + (size_t)k] & 0x3F);
        }
        if (!bon || (suite == 2 && code < 0x800) || (suite == 3 && (code < 0x10000 || code > 0x10FFFF)) || (code >= 0xD800 && code <= 0xDFFF)) {
            free(texte);
            return NULL;
        }
        texte[l++] = code ? (wchar_t)code : 0xFFFD; /* Un octet nul terminerait la chaîne : on le compte comme perdu. */
        i += (size_t)suite + 1;
    }
    texte[l] = 0;
    return texte;
}

/* La locale est C.UTF-8 : la bibliothèque C sait faire l'autre sens. */
static char *vers_utf8(const wchar_t *texte)
{
    size_t taille = wcslen(texte) * 4 + 1;
    char *octets = obtenir(NULL, taille);
    if (wcstombs(octets, texte, taille) == (size_t)-1)
        arreter("texte impossible à écrire en UTF-8", "");
    return octets;
}

static wchar_t *depuis_1252(const unsigned char *o, size_t n)
{
    wchar_t *texte = obtenir(NULL, (n + 1) * sizeof *texte);
    for (size_t i = 0; i < n; i++)
        texte[i] = !o[i] ? 0xFFFD : o[i] >= 0x80 && o[i] < 0xA0 ? CP1252[o[i] - 0x80] : o[i];
    texte[n] = 0;
    return texte;
}

/* « Ã© » : du UTF-8 lu une fois de trop en Windows-1252. On refait le chemin à l'envers. NULL s'il n'y a rien à réparer. */
static wchar_t *reparer(const wchar_t *texte)
{
    size_t n = wcslen(texte), i;
    unsigned char *octets = obtenir(NULL, n + 1);
    for (i = 0; i < n; i++) {
        const wchar_t *rang = texte[i] == 0xFFFD ? NULL : wmemchr(CP1252, texte[i], NOMBRE(CP1252));
        if (texte[i] < 0x80 || (texte[i] >= 0xA0 && texte[i] <= 0xFF))
            octets[i] = (unsigned char)texte[i];
        else if (rang)
            octets[i] = (unsigned char)(0x80 + (rang - CP1252));
        else
            break;
    }
    wchar_t *repare = i == n ? depuis_utf8(octets, n) : NULL;
    free(octets);
    if (repare && !wcscmp(repare, texte)) {
        free(repare);
        repare = NULL;
    }
    return repare;
}

/* UTF-8 d'abord : un texte Windows-1252 accentué n'y est presque jamais valide. */
static wchar_t *decoder(const unsigned char *octets, size_t n, const char **correction)
{
    *correction = NULL;
    if (n >= 3 && !memcmp(octets, "\xEF\xBB\xBF", 3)) {
        octets += 3;
        n -= 3;
    }
    wchar_t *texte = depuis_utf8(octets, n);
    if (!texte) {
        *correction = "windows-1252";
        return depuis_1252(octets, n);
    }
    wchar_t *repare = reparer(texte);
    if (!repare)
        return texte;
    free(texte);
    *correction = "double-encodage";
    return repare;
}

/* iswspace laisse de côté les espaces insécables, que les textes français contiennent partout. */
static bool blanc(wchar_t c)
{
    return iswspace((wint_t)c) || c == 0xA0 || c == 0x202F || c == 0x2007 || c == 0x85;
}

static int compter(const wchar_t *texte, size_t n)
{
    int mots = 0;
    for (size_t i = 0; i < n; i++)
        mots += !blanc(texte[i]) && (i == 0 || blanc(texte[i - 1]));
    return mots;
}

/* La bibliothèque standard ne connaît pas les entités HTML. Cette table suffit au français. */
static const struct { const wchar_t *nom; wchar_t lettre; } ENTITES[] = {
    {L"amp", L'&'}, {L"lt", L'<'}, {L"gt", L'>'}, {L"quot", L'"'}, {L"apos", L'\''}, {L"laquo", L'«'}, {L"raquo", L'»'}, {L"hellip", L'…'}, {L"rsquo", L'’'},
    {L"euro", L'€'}, {L"deg", L'°'}, {L"agrave", L'à'}, {L"acirc", L'â'}, {L"ccedil", L'ç'}, {L"eacute", L'é'}, {L"egrave", L'è'}, {L"ecirc", L'ê'}, {L"euml", L'ë'},
    {L"icirc", L'î'}, {L"iuml", L'ï'}, {L"ocirc", L'ô'}, {L"ugrave", L'ù'}, {L"ucirc", L'û'}, {L"uuml", L'ü'}, {L"oelig", L'œ'}, {L"Agrave", L'À'}, {L"Acirc", L'Â'},
    {L"Ccedil", L'Ç'}, {L"Eacute", L'É'}, {L"Egrave", L'È'}, {L"Ecirc", L'Ê'}, {L"Icirc", L'Î'}, {L"Ocirc", L'Ô'}, {L"Ucirc", L'Û'}, {L"OElig", L'Œ'}, {L"nbsp", L'\u00a0'}};

/* Remplace sur place : le résultat n'est jamais plus long que l'entrée. */
static void entites(wchar_t *texte)
{
    wchar_t *sortie = texte;
    while (*texte) {
        const wchar_t *fin = *texte == L'&' ? wcschr(texte, L';') : NULL;
        wchar_t lettre = 0;
        if (fin) {
            size_t n = (size_t)(fin - texte) - 1;
            for (size_t i = 0; i < NOMBRE(ENTITES) && !lettre; i++)
                if (wcslen(ENTITES[i].nom) == n && !wcsncmp(ENTITES[i].nom, texte + 1, n))
                    lettre = ENTITES[i].lettre;
            if (!lettre && texte[1] == L'#') {
                bool hexa = towlower((wint_t)texte[2]) == L'x';
                const wchar_t *chiffres = texte + (hexa ? 3 : 2);
                wchar_t *arret;
                unsigned long code = wcstoul(chiffres, &arret, hexa ? 16 : 10);
                if (iswxdigit((wint_t)*chiffres) && arret == fin)
                    lettre = code && code <= 0x10FFFF ? (wchar_t)code : 0xFFFD;
            }
        }
        *sortie++ = lettre ? lettre : *texte;
        texte = lettre ? (wchar_t *)fin + 1 : texte + 1;
    }
    *sortie = 0;
}

static bool parmi(const wchar_t *nom, const wchar_t *liste)
{
    const wchar_t *ou = *nom ? wcsstr(liste, nom) : NULL;
    for (size_t n = wcslen(nom); ou; ou = wcsstr(ou + 1, nom))
        if ((ou == liste || ou[-1] == L' ') && (!ou[n] || ou[n] == L' '))
            return true;
    return false;
}

/* Une seule lecture, de gauche à droite. Assez pour des pages simples et connues : une page quelconque demande un vrai analyseur. */
static wchar_t *extraire_html(const wchar_t *s)
{
    wchar_t *bas = wcsdup(s), *texte = NULL;
    size_t taille;
    bool apres_blanc = false;
    for (wchar_t *c = bas; *c; c++)
        *c = (wchar_t)towlower((wint_t)*c);
    FLUX_LARGE(f, texte, taille);
    for (size_t i = 0; s[i]; i++) {
        const wchar_t *fin;
        if (!wcsncmp(s + i, L"<!--", 4) && (fin = wcsstr(s + i, L"-->"))) {
            i = (size_t)(fin - s) + 2;
            continue;
        }
        fin = s[i] == L'<' ? wcschr(s + i, L'>') : NULL;
        if (!fin || fin == s + i + 1) {
            if (!blanc(s[i]))
                fputwc(s[i], f);
            else if (!apres_blanc)
                fputwc(L' ', f);
            apres_blanc = blanc(s[i]);
            continue;
        }
        bool ferme = s[i + 1] == L'/';
        wchar_t nom[16] = {L'<', L'/'}; /* « </nom » : le début de la balise fermante à chercher. */
        for (size_t k = 0; k < 13 && iswalnum((wint_t)bas[i + 1 + ferme + k]); k++)
            nom[2 + k] = bas[i + 1 + ferme + k];
        const wchar_t *balise = nom + 2, *suite;
        if (!ferme && parmi(balise, L"script style nav header footer aside form noscript template head") && (suite = wcsstr(bas + i, nom))
            && (suite = wcschr(suite, L'>'))) {
            i = (size_t)(suite - bas); /* Rien de cet élément ne nous intéresse. */
            continue;
        }
        if (parmi(balise, L"h1 h2 h3 h4 h5 h6"))
            fwprintf(f, ferme ? L"\n\n" : L"\n\n%.*ls ", (int)(balise[1] - L'0'), L"######");
        else if (parmi(balise, L"td th"))
            fputws(ferme ? L" |" : L" ", f);
        else if (!ferme && parmi(balise, L"li tr"))
            fputws(balise[0] == L'l' ? L"\n- " : L"\n|", f);
        else if (parmi(balise, L"p div ul ol table br section main article pre"))
            fputws(L"\n\n", f);
        apres_blanc = false;
        i = (size_t)(fin - s);
    }
    fclose(f);
    free(bas);
    entites(texte);

    /* Chaque ligne perd ses blancs aux bords et ses espaces doubles. */
    wchar_t *sortie = texte;
    for (const wchar_t *c = texte; *c; c++) {
        bool bord = sortie == texte || sortie[-1] == L'\n';
        if (*c == L'\n')
            while (sortie > texte && sortie[-1] != L'\n' && blanc(sortie[-1]))
                sortie--;
        else if (blanc(*c) && (bord || (*c == L' ' && sortie[-1] == L' ')))
            continue;
        *sortie++ = *c;
    }
    *sortie = 0;
    return texte;
}

/* La valeur d'une balise « meta », à libérer. Vide si elle est absente. */
static wchar_t *meta(const wchar_t *source, const wchar_t *nom)
{
    wchar_t debut[64];
    swprintf(debut, NOMBRE(debut), L"<meta name=\"%ls\" content=\"", nom);
    const wchar_t *ou = wcsstr(source, debut);
    wchar_t *valeur = wcsdup(ou ? ou + wcslen(debut) : L"");
    valeur[wcscspn(valeur, L"\"")] = 0;
    entites(valeur);
    return valeur;
}

/* La normalisation Unicode complète demande une bibliothèque, comme ICU. Cette table compose les lettres latines
 * courantes : assez pour le français, pas pour le vietnamien. */
static wchar_t composer(wchar_t lettre, wchar_t accent)
{
    static const struct { wchar_t accent; const wchar_t *seules, *accentuees; } TABLE[] = {
        {0x300, L"AEIOUaeiou", L"ÀÈÌÒÙàèìòù"}, {0x301, L"AEIOUYaeiouy", L"ÁÉÍÓÚÝáéíóúý"}, {0x302, L"AEIOUaeiou", L"ÂÊÎÔÛâêîôû"}, {0x303, L"ANOano", L"ÃÑÕãñõ"},
        {0x308, L"AEIOUYaeiouy", L"ÄËÏÖÜŸäëïöüÿ"}, {0x30A, L"Aa", L"Åå"}, {0x327, L"Cc", L"Çç"}};
    for (size_t i = 0; i < NOMBRE(TABLE); i++) {
        const wchar_t *rang = TABLE[i].accent == accent ? wcschr(TABLE[i].seules, lettre) : NULL;
        if (rang && *rang)
            return TABLE[i].accentuees[rang - TABLE[i].seules];
    }
    return 0;
}

/* Sur place : aucune règle n'allonge le texte. */
static void normaliser(wchar_t *texte)
{
    wchar_t *s = texte, compose;
    for (const wchar_t *c = texte; *c; c++) {
        if (s > texte && (compose = composer(s[-1], *c))) {
            s[-1] = compose;
            continue;
        }
        if (wcschr(L"\u200b\u200c\u200d\u2060\ufeff\u00ad", *c) || (*c == L'\r' && c[1] == L'\n'))
            continue;
        wchar_t vers = *c == L'\r' ? L'\n' : wcschr(L"\u00a0\u202f\u2009", *c) ? L' ' : *c;
        if (vers == L'\n') {
            while (s > texte && (s[-1] == L' ' || s[-1] == L'\t'))
                s--;
            if (s == texte || (s - texte >= 2 && s[-1] == L'\n' && s[-2] == L'\n')) /* Ni au début, ni trois de suite. */
                continue;
        }
        *s++ = vers;
    }
    while (s > texte && wcschr(L" \t\n", s[-1]))
        s--;
    *s = 0;
}

struct document {
    const char *source; /* Appartient à l'entrée. */
    char empreinte[HEXA];
    const char *correction;
    wchar_t *texte;
    char *date, *equipe;
    int mots, fragments;
    wchar_t **bardeaux;
    size_t nombre_bardeaux;
};

static void liberer(struct document *d)
{
    for (size_t i = 0; i < d->nombre_bardeaux; i++)
        free(d->bardeaux[i]);
    free(d->bardeaux);
    free(d->texte);
    free(d->date);
    free(d->equipe);
}

/* Sépare les métadonnées placées entre deux lignes « --- », et les range dans date et equipe. */
static void entete(wchar_t *texte, wchar_t **date, wchar_t **equipe)
{
    wchar_t *fin = wcsncmp(texte, L"---\n", 4) ? NULL : wcsstr(texte + 3, L"\n---\n");
    if (!fin)
        return;
    *fin = 0;
    wchar_t *memoire;
    for (wchar_t *ligne = wcstok(texte + 4, L"\n", &memoire); ligne && texte + 4 < fin; ligne = wcstok(NULL, L"\n", &memoire)) {
        wchar_t *valeur = wcschr(ligne, L':');
        if (!valeur)
            continue;
        *valeur++ = 0;
        while (blanc(*valeur))
            valeur++;
        wchar_t **ou = !wcscmp(ligne, L"date") ? date : !wcscmp(ligne, L"equipe") ? equipe : NULL;
        if (ou) {
            free(*ou);
            *ou = wcsdup(valeur);
        }
    }
    fin += 5;
    while (*fin == L'\n')
        fin++;
    wmemmove(texte, fin, wcslen(fin) + 1);
}

/* Numéro de la ligne qui contient un secret, ou 0. */
static int secret(const char *texte)
{
    static const struct { const char *motif; int options; } SECRETS[] = {
        {"(mot de passe|password|api[_ -]?key|jeton|token)[[:space:]]*[:=][[:space:]]*[^[:space:]]{8,}", REG_EXTENDED | REG_ICASE},
        {"-----BEGIN [A-Z ]*PRIVATE KEY-----", REG_EXTENDED}};
    int ligne = 0;
    for (size_t i = 0; i < NOMBRE(SECRETS) && !ligne; i++) {
        regex_t expression;
        regmatch_t ou;
        if (regcomp(&expression, SECRETS[i].motif, SECRETS[i].options))
            arreter("expression régulière invalide", SECRETS[i].motif);
        if (!regexec(&expression, texte, 1, &ou, 0)) {
            ligne = 1;
            for (regoff_t k = 0; k < ou.rm_so; k++)
                ligne += texte[k] == '\n';
        }
        regfree(&expression);
    }
    return ligne;
}

struct refus {
    const char *source;
    char empreinte[HEXA];
    const char *motif;
    char detail[320];
};

__attribute__((format(printf, 3, 4))) static bool refuser(struct refus *r, const char *motif, const char *format, ...)
{
    va_list valeurs;
    va_start(valeurs, format);
    vsnprintf(r->detail, sizeof r->detail, format, valeurs);
    va_end(valeurs);
    r->motif = motif;
    return false;
}

/* Remplit le document et rend vrai, ou remplit le refus et rend faux. */
static bool preparer(const char *source, const char *octets, size_t n, struct document *d, struct refus *r)
{
    *d = (struct document){.source = source};
    *r = (struct refus){.source = source};
    empreinte(octets, n, d->empreinte);
    strcpy(r->empreinte, d->empreinte);
    size_t vides = 0;
    while (vides < n && isspace((unsigned char)octets[vides]))
        vides++;
    if (vides == n)
        return refuser(r, "vide", "0 octet utile");
    const char *point = strrchr(source, '.'), *extension = point && point != source ? point : "";
    bool html = !strcasecmp(extension, ".html");
    if (!html && strcasecmp(extension, ".md") && strcasecmp(extension, ".txt"))
        return refuser(r, "format", "%.32s : extraction nécessaire", *extension ? extension : "sans extension");

    d->texte = decoder((const unsigned char *)octets, n, &d->correction);
    wchar_t *date = html ? meta(d->texte, L"date") : wcsdup(L""), *equipe = html ? meta(d->texte, L"equipe") : wcsdup(L"");
    if (html) {
        wchar_t *brut = d->texte;
        d->texte = extraire_html(brut);
        free(brut);
    }
    normaliser(d->texte);
    entete(d->texte, &date, &equipe);
    d->date = vers_utf8(date);
    d->equipe = vers_utf8(equipe);
    free(date);
    free(equipe);

    int perdus = 0;
    for (const wchar_t *c = d->texte; *c; c++)
        perdus += *c == 0xFFFD;
    d->mots = compter(d->texte, wcslen(d->texte));
    if (perdus)
        return refuser(r, "illisible", "%d caractères perdus", perdus);
    if (d->mots < MOTS_MIN)
        return refuser(r, "trop_court", "%d mots", d->mots);
    char *utf8 = vers_utf8(d->texte);
    int ligne = secret(utf8);
    free(utf8);
    return !ligne || refuser(r, "secret", "ligne %d", ligne); /* Le détail donne la ligne, jamais la valeur. */
}

/* --- Doublons --- */

static int par_texte(const void *a, const void *b)
{
    return wcscmp(*(wchar_t *const *)a, *(wchar_t *const *)b);
}

/* Les suites de cinq mots, triées et sans doublon. Deux listes triées se comparent en une seule lecture. */
static void calculer_bardeaux(struct document *d)
{
    wchar_t *bas = wcsdup(d->texte), **mots = NULL;
    size_t n = 0;
    for (wchar_t *c = bas; *c;) {
        if (!iswalnum((wint_t)*c)) {
            *c++ = 0;
            continue;
        }
        mots = obtenir(mots, (n + 1) * sizeof *mots);
        for (mots[n++] = c; *c && iswalnum((wint_t)*c); c++)
            *c = (wchar_t)towlower((wint_t)*c);
    }
    size_t total = n >= TAILLE_BARDEAU ? n - TAILLE_BARDEAU + 1 : 1;
    d->bardeaux = obtenir(NULL, total * sizeof *d->bardeaux);
    for (size_t i = 0; i < total; i++) {
        size_t taille;
        FLUX_LARGE(f, d->bardeaux[i], taille);
        for (size_t k = i; k < n && k < i + TAILLE_BARDEAU; k++)
            fwprintf(f, L"%ls ", mots[k]);
        fclose(f);
    }
    qsort(d->bardeaux, total, sizeof *d->bardeaux, par_texte);
    for (size_t i = 0; i < total; i++) {
        if (d->nombre_bardeaux && !wcscmp(d->bardeaux[i], d->bardeaux[d->nombre_bardeaux - 1]))
            free(d->bardeaux[i]);
        else
            d->bardeaux[d->nombre_bardeaux++] = d->bardeaux[i];
    }
    free(mots);
    free(bas);
}

static double ressemblance(const struct document *a, const struct document *b)
{
    size_t i = 0, j = 0, communs = 0;
    while (i < a->nombre_bardeaux && j < b->nombre_bardeaux) {
        int ordre = wcscmp(a->bardeaux[i], b->bardeaux[j]);
        communs += !ordre;
        i += ordre <= 0;
        j += ordre >= 0;
    }
    return (double)communs / (double)(a->nombre_bardeaux + b->nombre_bardeaux - communs);
}

/* Le plus récent d'abord ; à date égale, le nom le plus court, puis l'ordre alphabétique. */
static int par_preference(const void *x, const void *y)
{
    const struct document *a = x, *b = y;
    int ordre = strcmp(b->date, a->date);
    size_t la = strlen(a->source), lb = strlen(b->source);
    return ordre ? ordre : la != lb ? (la > lb) - (la < lb) : strcmp(a->source, b->source);
}

static int documents_par_source(const void *a, const void *b)
{
    return strcmp(((const struct document *)a)->source, ((const struct document *)b)->source);
}

static int refus_par_source(const void *a, const void *b)
{
    return strcmp(((const struct refus *)a)->source, ((const struct refus *)b)->source);
}

/* Garde un document par groupe, au début du tableau. Rend leur nombre. */
static size_t separer_doublons(struct document *d, size_t n, struct refus *refus, size_t *refuses)
{
    size_t gardes = 0;
    qsort(d, n, sizeof *d, par_preference);
    for (size_t i = 0; i < n; i++) {
        calculer_bardeaux(&d[i]);
        size_t k = 0;
        double r = 0;
        while (k < gardes && (r = ressemblance(&d[i], &d[k])) < SEUIL)
            k++;
        if (k == gardes) {
            d[gardes++] = d[i];
            continue;
        }
        struct refus *q = &refus[(*refuses)++];
        *q = (struct refus){.source = d[i].source};
        strcpy(q->empreinte, d[i].empreinte);
        refuser(q, wcscmp(d[i].texte, d[k].texte) ? "quasi_doublon" : "doublon", "%.255s à %d %%", d[k].source, (int)(r * 100));
        liberer(&d[i]);
    }
    return gardes;
}

/* --- Découpage --- */

/* 0 si la ligne n'est pas un titre. */
static size_t niveau(const wchar_t *ligne)
{
    size_t n = wcsspn(ligne, L"#");
    return n >= 1 && n <= 6 && ligne[n] == L' ' ? n : 0;
}

static bool code(const wchar_t *ligne)
{
    return !wcsncmp(ligne, L"```", 3);
}

static void ligne_json(FILE *f, cJSON *objet)
{
    char *texte = cJSON_PrintUnformatted(objet);
    fprintf(f, "%s\n", texte);
    free(texte);
    cJSON_Delete(objet);
}

struct decoupe {
    const struct document *document;
    wchar_t **lignes; /* La ligne n est à l'indice n - 1. */
    wchar_t *chemin[7];
    size_t debut, fin; /* debut vaut 0 quand aucun fragment n'est ouvert. */
    int mots, nombre;
    char **vus; /* Les empreintes déjà rendues : deux fragments identiques reçoivent un rang différent. */
    FILE *sortie;
};

static void fermer(struct decoupe *c)
{
    if (!c->debut)
        return;
    char *titre = NULL, *texte = NULL, *identite = NULL, hexa[HEXA];
    size_t taille;
    bool premier = true;
    FLUX(t, titre, taille);
    for (int i = 1; i <= 6; i++)
        if (c->chemin[i]) {
            fprintf(t, "%s%ls", premier ? "" : " > ", c->chemin[i]);
            premier = false;
        }
    fclose(t);
    FLUX(x, texte, taille);
    for (size_t i = c->debut; i <= c->fin; i++)
        fprintf(x, "%s%ls", i > c->debut ? "\n" : "", c->lignes[i - 1]);
    fclose(x);
    for (int rang = 1;; rang++) {
        /* Sans numéro de ligne : corriger une section ne change pas l'identité des autres. */
        if (asprintf(&identite, "%s\n%s\n%d\n%s", c->document->source, titre, rang, texte) < 0)
            arreter("mémoire insuffisante", "");
        empreinte(identite, strlen(identite), hexa);
        free(identite);
        bool vu = false;
        for (int i = 0; i < c->nombre; i++)
            vu = vu || !strcmp(c->vus[i], hexa);
        if (!vu)
            break;
    }
    c->vus = obtenir(c->vus, (size_t)(c->nombre + 1) * sizeof *c->vus);
    c->vus[c->nombre++] = strdup(hexa);
    hexa[16] = '\0';
    cJSON *f = cJSON_CreateObject();
    cJSON_AddStringToObject(f, "id", hexa);
    cJSON_AddStringToObject(f, "source", c->document->source);
    cJSON_AddStringToObject(f, "empreinte", c->document->empreinte);
    cJSON_AddStringToObject(f, "chaine", CHAINE);
    cJSON_AddStringToObject(f, "titre", titre);
    cJSON_AddNumberToObject(f, "debut", (double)c->debut);
    cJSON_AddNumberToObject(f, "fin", (double)c->fin);
    cJSON_AddNumberToObject(f, "mots", c->mots);
    cJSON_AddStringToObject(f, "date", c->document->date);
    cJSON_AddStringToObject(f, "equipe", c->document->equipe);
    cJSON_AddStringToObject(f, "texte", texte);
    ligne_json(c->sortie, f);
    free(titre);
    free(texte);
    c->debut = 0;
    c->mots = 0;
}

static wchar_t *rogner(wchar_t *texte)
{
    while (blanc(*texte))
        texte++;
    for (size_t n = wcslen(texte); n && blanc(texte[n - 1]); n--)
        texte[n - 1] = 0;
    return texte;
}

/* Un fragment ne traverse jamais un titre, et regroupe des blocs entiers. Un tableau ou un bloc de code reste entier. */
static int decouper(const struct document *d, FILE *sortie)
{
    const char *reglage = getenv("MOTS_MAX");
    int mots_max = reglage ? atoi(reglage) : 120;
    struct decoupe c = {.document = d, .sortie = sortie};
    wchar_t *copie = wcsdup(d->texte);
    size_t n = 0;
    for (wchar_t *reste = copie; reste;) {
        c.lignes = obtenir(c.lignes, (n + 1) * sizeof *c.lignes);
        c.lignes[n++] = reste;
        if ((reste = wcschr(reste, L'\n')))
            *reste++ = 0;
    }
    for (size_t i = 0; i < n;) {
        size_t debut = i++, niv = niveau(c.lignes[debut]);
        if (!compter(c.lignes[debut], wcslen(c.lignes[debut])))
            continue;
        if (niv) {
            fermer(&c);
            c.chemin[niv] = rogner(c.lignes[debut] + niv);
            for (size_t k = niv + 1; k <= 6; k++)
                c.chemin[k] = NULL;
            continue;
        }
        if (code(c.lignes[debut])) {
            while (i < n && !code(c.lignes[i]))
                i++;
            i += i < n;
        } else {
            while (i < n && compter(c.lignes[i], wcslen(c.lignes[i])) && !niveau(c.lignes[i]) && !code(c.lignes[i]))
                i++;
        }
        int mots = 0;
        for (size_t k = debut; k < i; k++)
            mots += compter(c.lignes[k], wcslen(c.lignes[k]));
        if (c.debut && c.mots + mots > mots_max)
            fermer(&c);
        if (!c.debut)
            c.debut = debut + 1;
        c.fin = i;
        c.mots += mots;
    }
    fermer(&c);
    for (int i = 0; i < c.nombre; i++)
        free(c.vus[i]);
    free(c.vus);
    free(c.lignes);
    free(copie);
    return c.nombre;
}

/* --- Sorties --- */

static char *chemin_de(const char *dossier, const char *nom)
{
    char *chemin;
    if (asprintf(&chemin, "%s/%s", dossier, nom) < 0)
        arreter("mémoire insuffisante", "");
    return chemin;
}

/* Un lecteur voit l'ancien fichier ou le nouveau, jamais une moitié. */
static void ecrire(const char *dossier, const char *nom, const char *contenu)
{
    char *chemin = chemin_de(dossier, nom), *provisoire = chemin_de(dossier, ".provisoire");
    FILE *f = fopen(provisoire, "wb");
    if (!f || fputs(contenu, f) == EOF || fclose(f) || rename(provisoire, chemin))
        arreter("écriture impossible :", chemin);
    free(provisoire);
    free(chemin);
}

static char *lire(const char *chemin, size_t *longueur)
{
    char *contenu = NULL, bloc[8192];
    FILE *f = fopen(chemin, "rb");
    if (!f)
        arreter("lecture impossible :", chemin);
    FLUX(m, contenu, *longueur);
    for (size_t n; (n = fread(bloc, 1, sizeof bloc, f)) > 0;)
        fwrite(bloc, 1, n, m);
    fclose(m);
    fclose(f);
    return contenu;
}

static void creer_dossier(const char *chemin)
{
    char *copie = strdup(chemin);
    for (char *c = copie + 1; *c; c++)
        if (*c == '/') { /* Les dossiers parents, un par un. */
            *c = '\0';
            mkdir(copie, 0755);
            *c = '/';
        }
    if (mkdir(copie, 0755) && errno != EEXIST)
        arreter("dossier impossible à créer :", chemin);
    free(copie);
}

struct entree {
    char *source, *octets;
    size_t longueur;
};

struct bilan {
    size_t documents, refuses;
    int fragments;
    bool refusee; /* Le document que l'on suit est-il en quarantaine ? */
};

/* Recalcule toute la sortie. « suivie » nomme le document dont on veut connaître le sort, ou vaut NULL. */
static struct bilan ingerer(const struct entree *entrees, size_t n, const char *sortie, const char *suivie)
{
    struct document *d = obtenir(NULL, n * sizeof *d);
    struct refus *refus = obtenir(NULL, n * sizeof *refus);
    size_t acceptes = 0, taille;
    struct bilan b = {0};
    for (size_t i = 0; i < n; i++) {
        if (preparer(entrees[i].source, entrees[i].octets, entrees[i].longueur, &d[acceptes], &refus[b.refuses]))
            acceptes++;
        else {
            liberer(&d[acceptes]);
            b.refuses++;
        }
    }
    b.documents = separer_doublons(d, acceptes, refus, &b.refuses);
    qsort(d, b.documents, sizeof *d, documents_par_source);
    qsort(refus, b.refuses, sizeof *refus, refus_par_source);

    char *textes = chemin_de(sortie, "textes"), *fragments = NULL, *documents = NULL, *quarantaine = NULL;
    creer_dossier(textes);
    FLUX(f, fragments, taille);
    FLUX(g, documents, taille);
    for (size_t i = 0; i < b.documents; i++) {
        d[i].fragments = decouper(&d[i], f);
        b.fragments += d[i].fragments;
        char *utf8 = vers_utf8(d[i].texte), *titre = NULL;
        ecrire(textes, d[i].source, utf8);
        for (char *l = utf8; l && !titre; l = strchr(l, '\n') ? strchr(l, '\n') + 1 : NULL)
            if (!strncmp(l, "# ", 2) && l[2] && l[2] != '\n')
                titre = strndup(l + 2, strcspn(l + 2, "\n"));
        cJSON *o = cJSON_CreateObject(), *corrections;
        cJSON_AddStringToObject(o, "source", d[i].source);
        cJSON_AddStringToObject(o, "empreinte", d[i].empreinte);
        cJSON_AddStringToObject(o, "chaine", CHAINE);
        corrections = cJSON_AddArrayToObject(o, "corrections");
        if (d[i].correction)
            cJSON_AddItemToArray(corrections, cJSON_CreateString(d[i].correction));
        cJSON_AddStringToObject(o, "titre", titre ? titre : d[i].source);
        cJSON_AddStringToObject(o, "date", d[i].date);
        cJSON_AddStringToObject(o, "equipe", d[i].equipe);
        cJSON_AddNumberToObject(o, "mots", d[i].mots);
        cJSON_AddNumberToObject(o, "fragments", d[i].fragments);
        ligne_json(g, o);
        free(titre);
        free(utf8);
    }
    fclose(f);
    fclose(g);
    FLUX(q, quarantaine, taille);
    for (size_t i = 0; i < b.refuses; i++) {
        cJSON *o = cJSON_CreateObject();
        cJSON_AddStringToObject(o, "source", refus[i].source);
        cJSON_AddStringToObject(o, "empreinte", refus[i].empreinte);
        cJSON_AddStringToObject(o, "motif", refus[i].motif);
        cJSON_AddStringToObject(o, "detail", refus[i].detail);
        ligne_json(q, o);
        b.refusee = b.refusee || (suivie && !strcmp(suivie, refus[i].source));
    }
    fclose(q);

    DIR *dossier = opendir(textes);
    for (struct dirent *e; dossier && (e = readdir(dossier));) {
        struct document cherche = {.source = e->d_name};
        if (!strcmp(e->d_name, ".") || !strcmp(e->d_name, "..") || bsearch(&cherche, d, b.documents, sizeof *d, documents_par_source))
            continue;
        if (unlinkat(dirfd(dossier), e->d_name, 0)) /* Le texte d'un document disparu. */
            arreter("effacement impossible :", e->d_name);
    }
    if (dossier)
        closedir(dossier);
    ecrire(sortie, "documents.jsonl", documents);
    ecrire(sortie, "quarantaine.jsonl", quarantaine);
    ecrire(sortie, "fragments.jsonl", fragments);
    for (size_t i = 0; i < b.documents; i++)
        liberer(&d[i]);
    free(d);
    free(refus);
    free(textes);
    free(fragments);
    free(documents);
    free(quarantaine);
    return b;
}

/* --- Au fil de l'eau --- */

/* NULL si le texte n'est pas du base64 strict. */
static char *depuis_base64(const char *texte, size_t *longueur)
{
    static const char ALPHABET[] = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
    size_t n = strlen(texte), utiles = strspn(texte, ALPHABET);
    if (n % 4 || n - utiles > 2 || strspn(texte + utiles, "=") != n - utiles)
        return NULL;
    char *octets = obtenir(NULL, n + 1);
    uint32_t reserve = 0;
    int bits = 0;
    *longueur = 0;
    for (size_t i = 0; i < utiles; i++) {
        reserve = reserve << 6 | (uint32_t)(strchr(ALPHABET, texte[i]) - ALPHABET);
        if ((bits += 6) >= 8)
            octets[(*longueur)++] = (char)(reserve >> (bits -= 8) & 0xFF);
    }
    return octets;
}

static const char *champ(const cJSON *objet, const char *nom)
{
    return cJSON_GetStringValue(cJSON_GetObjectItemCaseSensitive(objet, nom));
}

/* Rend « depot », « suppression », ou NULL si le message est invalide. */
static const char *valider(const cJSON *m)
{
    static const char LETTRES[] = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789._-";
    const char *source = champ(m, "source"), *action = champ(m, "action"), *contenu = champ(m, "contenu");
    const cJSON *version = cJSON_GetObjectItemCaseSensitive(m, "version");
    if (!champ(m, "id") || !source || !action || !cJSON_IsNumber(version) || version->valuedouble != (double)(int64_t)version->valuedouble)
        return NULL;
    if (!isalnum((unsigned char)*source) || source[strspn(source, LETTRES)] || strlen(source) > 200)
        return NULL;
    if (!strcmp(action, "suppression"))
        return action;
    size_t n;
    char *octets = !strcmp(action, "depot") && contenu ? depuis_base64(contenu, &n) : NULL;
    free(octets);
    return octets ? action : NULL;
}

static struct bilan recalculer(const cJSON *depot, const char *sortie, const char *suivie)
{
    struct entree *entrees = obtenir(NULL, (size_t)cJSON_GetArraySize(depot) * sizeof *entrees);
    size_t n = 0;
    const cJSON *d;
    cJSON_ArrayForEach(d, depot)
    {
        if (strcmp(champ(d, "action"), "depot"))
            continue;
        entrees[n] = (struct entree){.source = d->string};
        entrees[n].octets = depuis_base64(champ(d, "contenu"), &entrees[n].longueur);
        if (!entrees[n].octets)
            arreter("dépôt abîmé :", d->string);
        n++;
    }
    struct bilan b = ingerer(entrees, n, sortie, suivie);
    for (size_t i = 0; i < n; i++)
        free(entrees[i].octets);
    free(entrees);
    return b;
}

static const char *appliquer(cJSON *depot, const cJSON *m, const char *action, const char *sortie)
{
    const char *source = champ(m, "source");
    const cJSON *connu = cJSON_GetObjectItemCaseSensitive(depot, source);
    double version = cJSON_GetNumberValue(cJSON_GetObjectItemCaseSensitive(m, "version"));
    double ancienne = connu ? cJSON_GetNumberValue(cJSON_GetObjectItemCaseSensitive(connu, "version")) : version - 1;
    if (version <= ancienne)
        return version < ancienne ? "ancien" : "deja_vu";
    /* Une suppression laisse une trace : sans elle, un vieux dépôt en retard ferait revivre le document. */
    bool depose = !strcmp(action, "depot");
    cJSON *nouveau = cJSON_CreateObject();
    cJSON_AddNumberToObject(nouveau, "version", version);
    cJSON_AddStringToObject(nouveau, "action", action);
    cJSON_AddStringToObject(nouveau, "contenu", depose ? champ(m, "contenu") : "");
    cJSON_DeleteItemFromObjectCaseSensitive(depot, source);
    cJSON_AddItemToObject(depot, source, nouveau);
    char *etat = cJSON_PrintUnformatted(depot);
    ecrire(sortie, "depot.json", etat);
    free(etat);
    struct bilan b = recalculer(depot, sortie, source);
    return !depose ? "supprime" : b.refusee ? "quarantaine" : "ingere";
}

/* Chaque message met à jour le dépôt, puis tout est recalculé. Rejouer un message ne change rien. */
static void suivre(const char *sortie)
{
    creer_dossier(sortie);
    char *chemin = chemin_de(sortie, "depot.json"), *etat = NULL, *ligne = NULL;
    size_t taille = 0;
    if (!access(chemin, F_OK))
        etat = lire(chemin, &taille);
    cJSON *depot = etat ? cJSON_Parse(etat) : cJSON_CreateObject();
    if (!depot)
        arreter("dépôt illisible :", chemin);
    free(etat);
    free(chemin);
    recalculer(depot, sortie, NULL); /* Répare une sortie laissée incomplète par un arrêt brutal. */
    for (taille = 0; getline(&ligne, &taille, stdin) > 0;) {
        cJSON *m = cJSON_Parse(ligne), *reponse = cJSON_CreateObject();
        const char *action = valider(m);
        cJSON_AddItemToObject(reponse, "id", action ? cJSON_CreateString(champ(m, "id")) : cJSON_CreateNull());
        cJSON_AddStringToObject(reponse, "resultat", action ? appliquer(depot, m, action, sortie) : "invalide");
        ligne_json(stdout, reponse);
        fflush(stdout);
        cJSON_Delete(m);
    }
    free(ligne);
    cJSON_Delete(depot);
}

static int par_chemin(const void *a, const void *b)
{
    return strcmp(*(char *const *)a, *(char *const *)b);
}

static void dossiers(const char *sortie, char **noms, int nombre)
{
    char **chemins = NULL;
    size_t n = 0, uniques = 0;
    for (int i = 0; i < nombre; i++) {
        DIR *dossier = opendir(noms[i]);
        if (!dossier)
            arreter("dossier illisible :", noms[i]);
        for (struct dirent *e; (e = readdir(dossier));) {
            struct stat infos;
            char *chemin = chemin_de(noms[i], e->d_name);
            if (stat(chemin, &infos) || !S_ISREG(infos.st_mode)) {
                free(chemin);
                continue;
            }
            chemins = obtenir(chemins, (n + 1) * sizeof *chemins);
            chemins[n++] = chemin;
        }
        closedir(dossier);
    }
    if (n)
        qsort(chemins, n, sizeof *chemins, par_chemin);
    struct entree *entrees = obtenir(NULL, n * sizeof *entrees);
    for (size_t i = 0; i < n; i++) {
        struct entree e = {.source = strrchr(chemins[i], '/') + 1};
        e.octets = lire(chemins[i], &e.longueur);
        size_t k = 0;
        while (k < uniques && strcmp(entrees[k].source, e.source))
            k++;
        if (k < uniques)
            free(entrees[k].octets); /* Le même nom dans deux dossiers : le dernier l'emporte. */
        else
            uniques++;
        entrees[k] = e;
    }
    struct bilan b = ingerer(entrees, uniques, sortie, NULL);
    printf("{\"documents\": %zu, \"fragments\": %d, \"quarantaine\": %zu}\n", b.documents, b.fragments, b.refuses);
    for (size_t i = 0; i < uniques; i++)
        free(entrees[i].octets);
    for (size_t i = 0; i < n; i++)
        free(chemins[i]);
    free(entrees);
    free(chemins);
}

int main(int n, char **a)
{
    setlocale(LC_CTYPE, "C.UTF-8"); /* Sans cet appel, towlower et iswalnum ne connaissent que l'ASCII. */
    if (n >= 4 && !strcmp(a[1], "dossier"))
        dossiers(a[2], a + 3, n - 3);
    else if (n == 3 && !strcmp(a[1], "messages"))
        suivre(a[2]);
    else
        arreter("usage : ingerer dossier <sortie> <entrée>... | ingerer messages <sortie>", "");
}
