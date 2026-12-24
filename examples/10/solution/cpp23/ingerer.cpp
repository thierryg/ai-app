// Ingestion documentaire rejouable. La sortie est une fonction de l'entrée : mêmes octets, même résultat.
//
//   ./ingerer dossier <sortie> <entrée>...
//   ./ingerer messages <sortie>              un message JSON par ligne sur l'entrée standard
#include <algorithm>
#include <array>
#include <clocale>
#include <cwctype>
#include <expected>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <iterator>
#include <map>
#include <nlohmann/json.hpp>
#include <openssl/evp.h>
#include <optional>
#include <print>
#include <ranges>
#include <regex.h>
#include <set>
#include <string>
#include <string_view>
#include <vector>

using json = nlohmann::ordered_json;
using namespace std::string_literals;
namespace fs = std::filesystem;

// Le texte est traité en std::wstring : sous Linux, un wchar_t contient un point de code entier. « é » y est une seule case.
using Texte = std::wstring;
using Vue = std::wstring_view;
using Metas = std::map<Texte, Texte>;

constexpr auto CHAINE = "1";         // À changer dès qu'une règle change : le lignage indique alors ce qui est à refaire.
constexpr int MOTS_MIN = 20;
constexpr double SEUIL = 0.8;

struct Refus { std::string motif, detail; };
template <class T> using Ou = std::expected<T, Refus>;

std::string empreinte(std::string_view octets) {
    std::array<unsigned char, EVP_MAX_MD_SIZE> resume;
    unsigned longueur = 0;
    EVP_Digest(octets.data(), octets.size(), resume.data(), &longueur, EVP_sha256(), nullptr);
    std::string hexa;
    for (unsigned i = 0; i < longueur; ++i) hexa += std::format("{:02x}", resume[i]);
    return hexa;
}

// --- Des octets au texte propre ---

/// Rien si les octets ne sont pas de l'UTF-8 : suite trop longue, demi-codet et code trop grand compris.
std::optional<Texte> depuis_utf8(std::string_view octets) {
    Texte texte;
    for (std::size_t i = 0; i < octets.size();) {
        const auto o = static_cast<unsigned char>(octets[i]);
        const int suite = o < 0x80 ? 0 : o >= 0xC2 && o <= 0xDF ? 1 : o >= 0xE0 && o <= 0xEF ? 2 : o >= 0xF0 && o <= 0xF4 ? 3 : -1;
        if (suite < 0 || i + suite >= octets.size()) return std::nullopt;
        char32_t code = suite == 0 ? o : o & (0x3F >> suite);
        for (int k = 1; k <= suite; ++k) {
            const auto s = static_cast<unsigned char>(octets[i + k]);
            if ((s & 0xC0) != 0x80) return std::nullopt;
            code = code << 6 | (s & 0x3F);
        }
        if ((suite == 2 && code < 0x800) || (suite == 3 && (code < 0x10000 || code > 0x10FFFF)) || (code >= 0xD800 && code <= 0xDFFF)) return std::nullopt;
        texte += static_cast<wchar_t>(code);
        i += suite + 1;
    }
    return texte;
}

std::string vers_utf8(Vue texte) {
    std::string octets;
    for (const char32_t c : texte) {
        if (c < 0x80) octets += static_cast<char>(c);
        else if (c < 0x800) octets += {static_cast<char>(0xC0 | c >> 6), static_cast<char>(0x80 | (c & 0x3F))};
        else if (c < 0x10000) octets += {static_cast<char>(0xE0 | c >> 12), static_cast<char>(0x80 | (c >> 6 & 0x3F)), static_cast<char>(0x80 | (c & 0x3F))};
        else octets += {static_cast<char>(0xF0 | c >> 18), static_cast<char>(0x80 | (c >> 12 & 0x3F)), static_cast<char>(0x80 | (c >> 6 & 0x3F)), static_cast<char>(0x80 | (c & 0x3F))};
    }
    return octets;
}

/// Les 32 codes que Windows-1252 ajoute à Latin-1. Cinq ne sont pas attribués.
constexpr std::array<char32_t, 32> CP1252{0x20AC, 0xFFFD, 0x201A, 0x0192, 0x201E, 0x2026, 0x2020, 0x2021, 0x02C6, 0x2030, 0x0160, 0x2039, 0x0152, 0xFFFD, 0x017D, 0xFFFD,
    0xFFFD, 0x2018, 0x2019, 0x201C, 0x201D, 0x2022, 0x2013, 0x2014, 0x02DC, 0x2122, 0x0161, 0x203A, 0x0153, 0xFFFD, 0x017E, 0x0178};

Texte depuis_1252(std::string_view octets) {
    Texte texte;
    for (const unsigned char o : octets) texte += static_cast<wchar_t>(o >= 0x80 && o < 0xA0 ? CP1252[o - 0x80] : o);
    return texte;
}

std::optional<std::string> vers_1252(Vue texte) {
    std::string octets;
    for (const char32_t c : texte) {
        const auto rang = std::ranges::find(CP1252, c);
        if (c < 0x80 || (c >= 0xA0 && c <= 0xFF)) octets += static_cast<char>(c);
        else if (rang != CP1252.end() && c != 0xFFFD) octets += static_cast<char>(0x80 + (rang - CP1252.begin()));
        else return std::nullopt;
    }
    return octets;
}

/// UTF-8 d'abord : un texte Windows-1252 accentué n'y est presque jamais valide.
std::pair<Texte, std::vector<std::string>> decoder(std::string_view octets) {
    auto texte = depuis_utf8(octets);
    if (!texte) return {depuis_1252(octets), {"windows-1252"}};
    if (texte->starts_with(L'\ufeff')) texte->erase(0, 1);
    // « Ã© » : du UTF-8 lu une fois de trop en Windows-1252. On refait le chemin à l'envers.
    if (const auto repare = vers_1252(*texte).and_then([](const auto& o) { return depuis_utf8(o); }); repare && *repare != *texte)
        return {*repare, {"double-encodage"}};
    return {*texte, {}};
}

/// iswspace laisse de côté les espaces insécables, que les textes français contiennent partout.
bool blanc(wchar_t c) { return std::iswspace(c) || c == 0xA0 || c == 0x202F || c == 0x2007 || c == 0x85; }

Vue rogner(Vue v) {
    while (!v.empty() && blanc(v.front())) v.remove_prefix(1);
    while (!v.empty() && blanc(v.back())) v.remove_suffix(1);
    return v;
}

int compter(Vue texte) {
    int mots = 0;
    bool dedans = false;
    for (const auto c : texte) {
        mots += !dedans && !blanc(c);
        dedans = !blanc(c);
    }
    return mots;
}

std::vector<Vue> couper(Vue texte, wchar_t signe) {
    std::vector<Vue> morceaux;
    for (std::size_t fin; (fin = texte.find(signe)) != Vue::npos; texte.remove_prefix(fin + 1)) morceaux.push_back(texte.substr(0, fin));
    morceaux.push_back(texte);
    return morceaux;
}

Texte recoller(std::ranges::input_range auto&& morceaux, Vue entre) {
    Texte texte;
    for (bool premier = true; const auto& m : morceaux) {
        if (!std::exchange(premier, false)) texte += entre;
        texte += m;
    }
    return texte;
}

// La bibliothèque standard ne connaît pas les entités HTML. Cette table suffit au français.
constexpr std::pair<Vue, wchar_t> ENTITES[] = {
    {L"amp", L'&'}, {L"lt", L'<'}, {L"gt", L'>'}, {L"quot", L'"'}, {L"apos", L'\''}, {L"laquo", L'«'}, {L"raquo", L'»'}, {L"hellip", L'…'}, {L"rsquo", L'’'},
    {L"euro", L'€'}, {L"deg", L'°'}, {L"agrave", L'à'}, {L"acirc", L'â'}, {L"ccedil", L'ç'}, {L"eacute", L'é'}, {L"egrave", L'è'}, {L"ecirc", L'ê'}, {L"euml", L'ë'},
    {L"icirc", L'î'}, {L"iuml", L'ï'}, {L"ocirc", L'ô'}, {L"ugrave", L'ù'}, {L"ucirc", L'û'}, {L"uuml", L'ü'}, {L"oelig", L'œ'}, {L"Agrave", L'À'}, {L"Acirc", L'Â'},
    {L"Ccedil", L'Ç'}, {L"Eacute", L'É'}, {L"Egrave", L'È'}, {L"Ecirc", L'Ê'}, {L"Icirc", L'Î'}, {L"Ocirc", L'Ô'}, {L"Ucirc", L'Û'}, {L"OElig", L'Œ'}, {L"nbsp", L'\u00a0'}};

Texte entites(Vue texte) {
    Texte rendu;
    while (!texte.empty()) {
        const auto fin = texte[0] == L'&' ? texte.find(L';') : Vue::npos;
        std::optional<wchar_t> lettre;
        if (fin != Vue::npos && fin > 1) {
            const auto nom = texte.substr(1, fin - 1);
            if (const auto e = std::ranges::find(ENTITES, nom, &std::pair<Vue, wchar_t>::first); e != std::end(ENTITES)) lettre = e->second;
            else if (nom[0] == L'#' && nom.size() > 1) {
                const bool hexa = std::towlower(nom[1]) == L'x';
                const Texte chiffres(nom.substr(hexa ? 2 : 1));
                wchar_t* arret;
                const auto code = std::wcstoul(chiffres.c_str(), &arret, hexa ? 16 : 10);
                if (!chiffres.empty() && std::iswxdigit(chiffres[0]) && !*arret) lettre = code > 0 && code <= 0x10FFFF ? static_cast<wchar_t>(code) : L'\ufffd';
            }
        }
        rendu += lettre.value_or(texte[0]);
        texte.remove_prefix(lettre ? fin + 1 : 1);
    }
    return rendu;
}

/// Une seule lecture, de gauche à droite. Assez pour des pages simples et connues : une page quelconque demande un vrai analyseur.
/// std::regex est à éviter ici : l'implémentation de GCC s'appelle elle-même à chaque caractère, et une longue page épuise la pile.
std::pair<Texte, Metas> extraire_html(Vue source) {
    static const std::set<Texte> IGNORES{L"script", L"style", L"nav", L"header", L"footer", L"aside", L"form", L"noscript", L"template", L"head"};
    static const std::set<Texte> PARAGRAPHES{L"p", L"div", L"ul", L"ol", L"table", L"br", L"section", L"main", L"article", L"pre"};
    Metas metas;
    for (const Texte nom : {L"date", L"equipe"})
        if (const auto debut = source.find(L"<meta name=\"" + nom + L"\" content=\""); debut != Vue::npos) {
            const auto valeur = source.substr(debut + nom.size() + 23);
            metas[nom] = entites(valeur.substr(0, valeur.find(L'"')));
        }
    const auto bas = source | std::views::transform([](wchar_t c) { return static_cast<wchar_t>(std::towlower(c)); }) | std::ranges::to<Texte>();
    Texte texte;
    bool apres_blanc = false;
    for (std::size_t i = 0; i < source.size(); ++i) {
        if (source.substr(i).starts_with(L"<!--"))
            if (const auto fin = source.find(L"-->", i); fin != Vue::npos) { i = fin + 2; continue; }
        const auto fin = source[i] == L'<' ? source.find(L'>', i) : Vue::npos;
        if (fin == Vue::npos || fin == i + 1) {
            if (!blanc(source[i])) texte += source[i];
            else if (!apres_blanc) texte += L' ';
            apres_blanc = blanc(source[i]);
            continue;
        }
        const bool ferme = bas[i + 1] == L'/';
        auto bout = i + 1 + ferme;
        while (bout < fin && std::iswalnum(bas[bout])) ++bout;
        const auto nom = bas.substr(i + 1 + ferme, bout - i - 1 - ferme);
        if (const auto suite = !ferme && IGNORES.contains(nom) ? bas.find(L"</" + nom, i) : Texte::npos; suite != Texte::npos) {
            i = std::min(bas.find(L'>', suite), bas.size() - 1);    // Rien de cet élément ne nous intéresse.
            continue;
        }
        if (nom.size() == 2 && nom[0] == L'h' && nom[1] >= L'1' && nom[1] <= L'6') texte += ferme ? L"\n\n" : L"\n\n" + Texte(nom[1] - L'0', L'#') + L" ";
        else if (nom == L"li" && !ferme) texte += L"\n- ";
        else if (nom == L"tr" && !ferme) texte += L"\n|";
        else if (nom == L"td" || nom == L"th") texte += ferme ? L" |" : L" ";
        else if (PARAGRAPHES.contains(nom)) texte += L"\n\n";
        apres_blanc = false;
        i = fin;
    }
    const auto decode = entites(texte);
    std::vector<Texte> lignes;
    for (const auto ligne : couper(decode, L'\n')) {
        auto mots = couper(ligne, L' ');
        std::erase(mots, L"");
        const auto propre = recoller(mots, L" ");
        lignes.emplace_back(rogner(propre));
    }
    return {recoller(lignes, L"\n"), metas};
}

/// La normalisation Unicode complète demande une bibliothèque, comme ICU. Cette table compose les lettres latines
/// courantes : assez pour le français, pas pour le vietnamien.
void composer(Texte& texte) {
    struct Accent { wchar_t signe; Vue seules, accentuees; };
    static constexpr Accent ACCENTS[] = {{0x300, L"AEIOUaeiou", L"ÀÈÌÒÙàèìòù"}, {0x301, L"AEIOUYaeiouy", L"ÁÉÍÓÚÝáéíóúý"}, {0x302, L"AEIOUaeiou", L"ÂÊÎÔÛâêîôû"},
        {0x303, L"ANOano", L"ÃÑÕãñõ"}, {0x308, L"AEIOUYaeiouy", L"ÄËÏÖÜŸäëïöüÿ"}, {0x30A, L"Aa", L"Åå"}, {0x327, L"Cc", L"Çç"}};
    Texte rendu;
    for (const auto c : texte) {
        const auto a = std::ranges::find(ACCENTS, c, &Accent::signe);
        const auto rang = a == std::end(ACCENTS) || rendu.empty() ? Vue::npos : a->seules.find(rendu.back());
        if (rang == Vue::npos) rendu += c;
        else rendu.back() = a->accentuees[rang];
    }
    texte = std::move(rendu);
}

Texte normaliser(Texte texte) {
    composer(texte);
    Texte propre;
    for (std::size_t i = 0; i < texte.size(); ++i) {
        const auto c = texte[i];
        if (Vue(L"\u200b\u200c\u200d\u2060\ufeff\u00ad").contains(c) || (c == L'\n' && i && texte[i - 1] == L'\r')) continue;
        const auto vers = c == L'\r' ? L'\n' : Vue(L"\u00a0\u202f\u2009").contains(c) ? L' ' : c;
        if (vers == L'\n') propre.erase(propre.find_last_not_of(L" \t") + 1);    // npos + 1 vaut 0 : tout est effacé, c'est voulu.
        if (vers != L'\n' || !propre.ends_with(L"\n\n")) propre += vers;
    }
    propre.erase(propre.find_last_not_of(L" \t") + 1);
    const auto debut = propre.find_first_not_of(L'\n');
    return debut == Texte::npos ? L"" : propre.substr(debut, propre.find_last_not_of(L'\n') - debut + 1);
}

/// Sépare les métadonnées placées entre deux lignes « --- ».
Texte entete(const Texte& texte, Metas& metas) {
    const auto lignes = couper(texte, L'\n');
    const auto fin = std::ranges::find(lignes | std::views::drop(1), Vue(L"---"));
    if (lignes[0] != L"---" || fin == lignes.end()) return texte;
    for (const auto ligne : std::ranges::subrange(lignes.begin() + 1, fin))
        if (const auto deux_points = ligne.find(L':'); deux_points != Vue::npos) metas[Texte(ligne.substr(0, deux_points))] = rogner(ligne.substr(deux_points + 1));
    return normaliser(recoller(std::ranges::subrange(fin + 1, lignes.end()), L"\n"));
}

/// Position d'un secret dans le texte, en UTF-8. regex.h, de POSIX, n'a pas le défaut de std::regex.
std::optional<std::size_t> secret(const std::string& texte) {
    for (const auto& [motif, options] : {std::pair{"(mot de passe|password|api[_ -]?key|jeton|token)[[:space:]]*[:=][[:space:]]*[^[:space:]]{8,}", REG_EXTENDED | REG_ICASE},
                                         std::pair{"-----BEGIN [A-Z ]*PRIVATE KEY-----", REG_EXTENDED}}) {
        regex_t expression;
        regmatch_t ou;
        if (regcomp(&expression, motif, options)) throw std::runtime_error("expression régulière invalide");
        const bool trouve = regexec(&expression, texte.c_str(), 1, &ou, 0) == 0;
        regfree(&expression);
        if (trouve) return ou.rm_so;
    }
    return std::nullopt;
}

struct Document {
    std::string source, empreinte;
    std::vector<std::string> corrections;
    std::string titre, date, equipe;
    Texte texte;
    int mots = 0;
    std::size_t fragments = 0;
};

Ou<Document> preparer(const std::string& source, const std::string& octets) {
    const auto refuser = [](std::string motif, std::string detail) { return std::unexpected(Refus{std::move(motif), std::move(detail)}); };
    if (octets.find_first_not_of(" \t\r\n\v\f") == std::string::npos) return refuser("vide", "0 octet utile");
    auto extension = fs::path(source).extension().string();
    std::ranges::transform(extension, extension.begin(), [](unsigned char c) { return static_cast<char>(std::tolower(c)); });
    if (extension != ".md" && extension != ".txt" && extension != ".html")
        return refuser("format", (extension.empty() ? "sans extension" : extension) + " : extraction nécessaire");
    auto [texte, corrections] = decoder(octets);
    Metas metas;
    if (extension == ".html") std::tie(texte, metas) = extraire_html(texte);
    texte = entete(normaliser(texte), metas);
    if (const auto perdus = std::ranges::count(texte, L'\ufffd')) return refuser("illisible", std::format("{} caractères perdus", perdus));
    const int mots = compter(texte);
    if (mots < MOTS_MIN) return refuser("trop_court", std::format("{} mots", mots));
    const auto utf8 = vers_utf8(texte);
    if (const auto ou = secret(utf8))                 // Le détail donne la ligne, jamais la valeur.
        return refuser("secret", std::format("ligne {}", std::ranges::count(utf8.substr(0, *ou), '\n') + 1));
    const auto lignes = couper(texte, L'\n');
    const auto titre = std::ranges::find_if(lignes, [](Vue l) { return l.starts_with(L"# ") && l.size() > 2; });
    return Document{source, empreinte(octets), corrections, titre == lignes.end() ? source : vers_utf8(titre->substr(2)), vers_utf8(metas[L"date"]), vers_utf8(metas[L"equipe"]), texte, mots};
}

// --- Doublons ---

std::set<Texte> bardeaux(Vue texte) {
    std::vector<Texte> mots(1);
    for (const auto c : texte) {
        if (std::iswalnum(c)) mots.back() += static_cast<wchar_t>(std::towlower(c));
        else if (!mots.back().empty()) mots.emplace_back();
    }
    if (mots.back().empty()) mots.pop_back();
    if (mots.size() < 5) return {recoller(mots, L" ")};
    std::set<Texte> ensemble;
    for (const auto fenetre : mots | std::views::slide(5)) ensemble.insert(recoller(fenetre, L" "));
    return ensemble;
}

struct Ecarte { std::string source, empreinte, motif, detail; };

/// Garde le plus récent de chaque groupe ; à date égale, le nom le plus court, puis l'ordre alphabétique.
std::vector<Document> separer_doublons(std::vector<Document> documents, std::vector<Ecarte>& quarantaine) {
    std::ranges::sort(documents, [](const auto& a, const auto& b) {
        return std::tuple(b.date, a.source.size(), a.source) < std::tuple(a.date, b.source.size(), b.source);
    });
    std::vector<Document> gardes;
    std::vector<std::set<Texte>> ensembles;
    for (auto& d : documents) {
        auto ensemble = bardeaux(d.texte);
        bool garder = true;
        for (std::size_t i = 0; garder && i < gardes.size(); ++i) {
            const auto communs = std::ranges::count_if(ensemble, [&](const auto& b) { return ensembles[i].contains(b); });
            const double ressemblance = static_cast<double>(communs) / static_cast<double>(ensemble.size() + ensembles[i].size() - communs);
            if (ressemblance < SEUIL) continue;
            quarantaine.push_back({d.source, d.empreinte, d.texte == gardes[i].texte ? "doublon" : "quasi_doublon",
                                   std::format("{} à {} %", gardes[i].source, static_cast<int>(ressemblance * 100))});
            garder = false;
        }
        if (garder) {
            gardes.push_back(std::move(d));
            ensembles.push_back(std::move(ensemble));
        }
    }
    return gardes;
}

// --- Découpage ---

/// 0 si la ligne n'est pas un titre.
std::size_t niveau(Vue ligne) {
    const auto n = ligne.find_first_not_of(L'#');
    return n != Vue::npos && n >= 1 && n <= 6 && ligne[n] == L' ' ? n : 0;
}

struct Bloc { std::size_t niveau, debut, fin; };      // Numéros de ligne, à partir de 1. Niveau 0 : ce n'est pas un titre.

/// Un tableau ou un bloc de code reste entier.
std::vector<Bloc> blocs(const std::vector<Vue>& lignes) {
    const auto vide = [&](std::size_t i) { return rogner(lignes[i]).empty(); };
    const auto code = [&](std::size_t i) { return lignes[i].starts_with(L"```"); };
    std::vector<Bloc> liste;
    for (std::size_t i = 0; i < lignes.size();) {
        const auto debut = i++;
        if (vide(debut)) continue;
        const auto n = niveau(lignes[debut]);
        if (!n && code(debut)) {
            while (i < lignes.size() && !code(i)) ++i;
            i = std::min(i + 1, lignes.size());
        } else if (!n) {
            while (i < lignes.size() && !vide(i) && !niveau(lignes[i]) && !code(i)) ++i;
        }
        liste.push_back({n, debut + 1, i});
    }
    return liste;
}

/// Un fragment ne traverse jamais un titre, et regroupe des blocs entiers jusqu'à MOTS_MAX mots.
std::vector<json> decouper(const Document& d) {
    static const int MOTS_MAX = std::getenv("MOTS_MAX") ? std::atoi(std::getenv("MOTS_MAX")) : 120;
    struct Groupe { std::size_t debut, fin; int mots; };
    const auto lignes = couper(d.texte, L'\n');
    std::map<std::size_t, Texte> chemin;
    std::map<std::pair<std::string, std::string>, int> vus;
    std::vector<json> fragments;
    std::optional<Groupe> courant;
    const auto fermer = [&] {
        if (!courant) return;
        const auto titre = vers_utf8(recoller(chemin | std::views::values, L" > "));
        const auto texte = vers_utf8(recoller(std::ranges::subrange(lignes.begin() + courant->debut - 1, lignes.begin() + courant->fin), L"\n"));
        // Sans numéro de ligne : corriger une section ne change pas l'identité des autres.
        const auto id = empreinte(std::format("{}\n{}\n{}\n{}", d.source, titre, ++vus[{titre, texte}], texte)).substr(0, 16);
        fragments.push_back({{"id", id}, {"source", d.source}, {"empreinte", d.empreinte}, {"chaine", CHAINE}, {"titre", titre}, {"debut", courant->debut},
                             {"fin", courant->fin}, {"mots", courant->mots}, {"date", d.date}, {"equipe", d.equipe}, {"texte", texte}});
        courant.reset();
    };
    for (const auto& b : blocs(lignes)) {
        if (b.niveau) {
            fermer();
            chemin.erase(chemin.lower_bound(b.niveau), chemin.end());
            chemin[b.niveau] = rogner(lignes[b.debut - 1].substr(b.niveau));
            continue;
        }
        int mots = 0;
        for (auto i = b.debut; i <= b.fin; ++i) mots += compter(lignes[i - 1]);
        if (courant && courant->mots + mots > MOTS_MAX) fermer();
        if (!courant) courant = {b.debut, b.fin, 0};
        courant->fin = b.fin;
        courant->mots += mots;
    }
    fermer();
    return fragments;
}

// --- Sorties ---

/// Un lecteur voit l'ancien fichier ou le nouveau, jamais une moitié.
void ecrire(const fs::path& chemin, std::string_view contenu) {
    const fs::path provisoire = chemin.string() + ".tmp";
    std::ofstream flux(provisoire, std::ios::binary);
    flux.write(contenu.data(), static_cast<std::streamsize>(contenu.size()));
    flux.close();
    if (!flux) throw std::runtime_error("écriture impossible : " + provisoire.string());
    fs::rename(provisoire, chemin);
}

void ecrire_lignes(const fs::path& chemin, const std::vector<json>& elements) {
    std::string contenu;
    for (const auto& e : elements) contenu += e.dump() + "\n";
    ecrire(chemin, contenu);
}

std::string lire(const fs::path& chemin) {
    std::ifstream flux(chemin, std::ios::binary);
    if (!flux) throw std::runtime_error("lecture impossible : " + chemin.string());
    return {std::istreambuf_iterator<char>(flux), {}};
}

struct Bilan { std::set<std::string> refuses; std::size_t documents, fragments; };

/// Recalcule toute la sortie à partir de {source : octets}.
Bilan ingerer(const std::map<std::string, std::string>& entrees, const fs::path& sortie) {
    std::vector<Document> documents;
    std::vector<Ecarte> quarantaine;
    for (const auto& [source, octets] : entrees) {
        if (auto d = preparer(source, octets)) documents.push_back(std::move(*d));
        else quarantaine.push_back({source, empreinte(octets), d.error().motif, d.error().detail});
    }
    auto gardes = separer_doublons(std::move(documents), quarantaine);
    std::ranges::sort(gardes, {}, &Document::source);
    std::ranges::sort(quarantaine, {}, &Ecarte::source);

    const auto textes = sortie / "textes";
    fs::create_directories(textes);
    std::vector<json> fragments, lignages, refus;
    std::set<std::string> attendus, refuses;
    for (const auto& d : gardes) {
        const auto nouveaux = decouper(d);
        fragments.insert(fragments.end(), nouveaux.begin(), nouveaux.end());
        ecrire(textes / d.source, vers_utf8(d.texte));
        attendus.insert(d.source);
        lignages.push_back({{"source", d.source}, {"empreinte", d.empreinte}, {"chaine", CHAINE}, {"corrections", d.corrections}, {"titre", d.titre},
                            {"date", d.date}, {"equipe", d.equipe}, {"mots", d.mots}, {"fragments", nouveaux.size()}});
    }
    std::vector<fs::path> perimes;                    // On note d'abord, on efface ensuite : modifier un dossier pendant qu'on le parcourt est imprévisible.
    for (const auto& f : fs::directory_iterator(textes))
        if (!attendus.contains(f.path().filename().string())) perimes.push_back(f.path());
    for (const auto& p : perimes) fs::remove(p);
    for (const auto& q : quarantaine) {
        refuses.insert(q.source);
        refus.push_back({{"source", q.source}, {"empreinte", q.empreinte}, {"motif", q.motif}, {"detail", q.detail}});
    }
    ecrire_lignes(sortie / "documents.jsonl", lignages);
    ecrire_lignes(sortie / "quarantaine.jsonl", refus);
    ecrire_lignes(sortie / "fragments.jsonl", fragments);
    return {refuses, gardes.size(), fragments.size()};
}

// --- Au fil de l'eau ---

/// Rien si le texte n'est pas du base64 strict.
std::optional<std::string> depuis_base64(std::string_view texte) {
    static constexpr std::string_view ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
    if (texte.size() % 4) return std::nullopt;
    for (int egal = 0; egal < 2 && texte.ends_with('='); ++egal) texte.remove_suffix(1);
    std::string octets;
    unsigned reserve = 0, bits = 0;
    for (const auto c : texte) {
        const auto valeur = ALPHABET.find(c);
        if (valeur == std::string_view::npos) return std::nullopt;
        reserve = reserve << 6 | static_cast<unsigned>(valeur);
        if ((bits += 6) >= 8) octets += static_cast<char>(reserve >> (bits -= 8) & 0xFF);
    }
    return octets;
}

struct Depose { std::int64_t version; std::string action, contenu; };
struct Message { std::string id, source; Depose depose; };

std::optional<Message> valider(const std::string& ligne) {
    const auto m = json::parse(ligne, nullptr, false);
    const auto texte = [&](const char* nom) { return m.contains(nom) && m[nom].is_string(); };
    if (!m.is_object() || !texte("id") || !texte("source") || !texte("action") || !m.contains("version") || !m["version"].is_number_integer()) return std::nullopt;
    const std::string source = m["source"], action = m["action"];
    const auto simple = [](unsigned char c) { return std::isalnum(c) && c < 0x80; };
    if (source.empty() || !simple(source[0]) || !std::ranges::all_of(source, [&](char c) { return simple(c) || c == '.' || c == '_' || c == '-'; })) return std::nullopt;
    if (action != "suppression" && !(action == "depot" && texte("contenu") && depuis_base64(m["contenu"].get<std::string>()))) return std::nullopt;
    return Message{m["id"], source, {m["version"], action, action == "depot" ? m["contenu"].get<std::string>() : ""}};
}

/// Chaque message met à jour le dépôt, puis tout est recalculé. Rejouer un message ne change rien.
void suivre(const fs::path& sortie) {
    fs::create_directories(sortie);
    const auto chemin = sortie / "depot.json";
    std::map<std::string, Depose> depot;
    // Nommer l'objet, sinon il est détruit avant le premier tour : items() ne garde qu'une référence vers lui.
    const auto ancien = fs::exists(chemin) ? json::parse(lire(chemin)) : json::object();
    for (const auto& [source, d] : ancien.items())
        depot[source] = {d.at("version"), d.at("action"), d.at("contenu")};
    const auto recalculer = [&] {
        std::map<std::string, std::string> entrees;
        for (const auto& [source, d] : depot)
            if (d.action == "depot") entrees[source] = depuis_base64(d.contenu).value();
        return ingerer(entrees, sortie);
    };
    recalculer();                                     // Répare une sortie laissée incomplète par un arrêt brutal.
    for (std::string ligne; std::getline(std::cin, ligne);) {
        json reponse{{"id", nullptr}, {"resultat", "invalide"}};
        if (const auto m = valider(ligne)) {
            const auto connu = depot.find(m->source);
            std::string resultat = connu != depot.end() && m->depose.version == connu->second.version ? "deja_vu" : "ancien";
            if (connu == depot.end() || m->depose.version > connu->second.version) {
                // Une suppression laisse une trace : sans elle, un vieux dépôt en retard ferait revivre le document.
                depot[m->source] = m->depose;
                json etat = json::object();
                for (const auto& [source, d] : depot) etat[source] = {{"version", d.version}, {"action", d.action}, {"contenu", d.contenu}};
                ecrire(chemin, etat.dump());
                const auto bilan = recalculer();
                resultat = m->depose.action == "suppression" ? "supprime" : bilan.refuses.contains(m->source) ? "quarantaine" : "ingere";
            }
            reponse = {{"id", m->id}, {"resultat", resultat}};
        }
        std::cout << reponse.dump() << std::endl;
    }
}

int main(int n, char** a) {
    std::setlocale(LC_CTYPE, "C.UTF-8");              // Sans cet appel, towlower et iswalnum ne connaissent que l'ASCII.
    const std::vector<std::string> arguments(a + 1, a + n);
    try {
        if (n >= 4 && arguments[0] == "dossier") {
            std::vector<fs::path> chemins;
            for (const auto& dossier : arguments | std::views::drop(2))
                for (const auto& f : fs::directory_iterator(dossier))
                    if (f.is_regular_file()) chemins.push_back(f.path());
            std::ranges::sort(chemins);
            std::map<std::string, std::string> entrees;
            for (const auto& c : chemins) entrees[c.filename().string()] = lire(c);
            const auto b = ingerer(entrees, arguments[1]);
            std::println("{}", json{{"documents", b.documents}, {"fragments", b.fragments}, {"quarantaine", b.refuses.size()}}.dump());
        } else if (n == 3 && arguments[0] == "messages") {
            suivre(arguments[1]);
        } else {
            std::println(stderr, "Usage : ingerer dossier <sortie> <entrée>... | ingerer messages <sortie>");
            return 1;
        }
    } catch (const std::exception& erreur) {
        std::println(stderr, "erreur : {}", erreur.what());
        return 1;
    }
}
