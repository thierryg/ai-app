// Prépare un jeu d'entraînement : une ligne annotée en entrée, une conversation ou un refus en sortie, puis un bilan.
#include <algorithm>
#include <array>
#include <charconv>
#include <cstdint>
#include <cstdlib>
#include <fstream>
#include <iostream>
#include <map>
#include <print>
#include <ranges>
#include <stdexcept>
#include <string>
#include <string_view>
#include <unordered_map>
#include <unordered_set>

#include <nlohmann/json.hpp>

using json = nlohmann::ordered_json; // Les clés restent dans l'ordre où on les écrit.
using namespace std::literals;

namespace {

constexpr std::array codes{"S1"sv, "S2"sv, "R1"sv, "R2"sv, "R3"sv, "A1"sv, "A2"sv, "P1"sv, "P2"sv, "C1"sv, "B1"sv, "N0"sv};
constexpr std::array secrets{"password="sv, "passwd="sv, "token="sv, "secret="sv, "api_key="sv, "authorization: bearer "sv};
constexpr auto consigne = "Sort one server log line. Reply with one JSON object only.";
constexpr std::size_t tournures_min = 3;

// L'exemple ne doit pas être appris. Le code dit pourquoi.
struct Refus { std::string code; };
struct Exemple { std::string ligne, code, cible, urgence; };

std::string minuscules(std::string s)
{
    std::ranges::transform(s, s.begin(), [](char c) { return c >= 'A' && c <= 'Z' ? static_cast<char>(c + 'a' - 'A') : c; });
    return s;
}

std::string_view urgence(std::string_view code, std::string_view ligne)
{
    return code == "N0" ? "none" : ligne.starts_with("prod-") ? "high" : "low";
}

std::string_view apres(std::string_view ligne) { return ligne.substr(ligne.find(' ') + 1); }

// Ce qui reste quand on retire ce qui varie : la machine, la cible et les nombres.
std::string tournure(std::string_view ligne, std::string_view cible)
{
    std::string reste, sortie;
    for (auto s = apres(ligne); !s.empty();) {
        const bool ici = !cible.empty() && s.starts_with(cible);
        reste += ici ? "{c}"sv : s.substr(0, 1);
        s.remove_prefix(ici ? cible.size() : 1);
    }
    bool chiffres = false;
    for (const char c : minuscules(reste)) {
        const bool chiffre = c >= '0' && c <= '9';
        if (!chiffre || !chiffres)
            sortie += chiffre ? '0' : c;
        chiffres = chiffre;
    }
    return sortie;
}

std::string simple(const json &objet, const char *cle)
{
    const auto trouve = objet.find(cle);
    if (trouve == objet.end() || !trouve->is_string())
        throw Refus{"champ"};
    const auto s = trouve->get<std::string>();
    if (s.empty() || std::ranges::any_of(s, [](unsigned char c) { return c < ' ' || c == 0x7f; }))
        throw Refus{"champ"};
    return s;
}

Exemple lire(const std::string &texte)
{
    const json e = json::parse(texte, nullptr, false);
    if (!e.is_object())
        throw Refus{"json"};
    const auto fiche = e.find("fiche");
    if (fiche == e.end() || !fiche->is_object() || fiche->size() != 3)
        throw Refus{"champ"};
    const Exemple x{simple(e, "ligne"), simple(*fiche, "code"), simple(*fiche, "target"), simple(*fiche, "urgency")};
    if (!x.ligne.contains(' '))
        throw Refus{"champ"};
    if (!std::ranges::contains(codes, x.code))
        throw Refus{"code"};
    if (x.urgence != urgence(x.code, x.ligne))
        throw Refus{"urgence"};
    if (!apres(x.ligne).contains(x.cible)) // Apprendre à recopier, jamais à inventer.
        throw Refus{"cible"};
    if (std::ranges::any_of(secrets, [bas = minuscules(x.ligne)](auto s) { return bas.contains(s); }))
        throw Refus{"secret"};
    return x;
}

// FNV-1a, 32 bits. std::hash changerait d'un compilateur à l'autre, et les exemples changeraient de côté.
std::uint32_t empreinte(std::string_view s)
{
    return std::ranges::fold_left(s, 0x811C9DC5u, [](std::uint32_t h, unsigned char o) { return (h ^ o) * 0x01000193u; });
}

struct Vue { std::string code; long nombre = 0; };
struct Compte { long exemples = 0; std::size_t tournures = 0; };

class Tri {
public:
    Tri(std::unordered_set<std::string> interdites, long maximum) : interdites_(std::move(interdites)), maximum_(maximum) {}

    json garder(const std::string &texte)
    {
        const Exemple e = lire(texte);
        const std::string t = tournure(e.ligne, e.cible);
        if (interdites_.contains(t))
            throw Refus{"fuite"};
        if (lignes_.contains(e.ligne))
            throw Refus{"doublon"};
        const auto vue = tournures_.find(t);
        if (vue != tournures_.end() && vue->second.code != e.code)
            throw Refus{"contradiction"};
        if ((vue == tournures_.end() ? 0 : vue->second.nombre) == maximum_)
            throw Refus{"trop"};
        lignes_.insert(e.ligne);
        Vue &v = tournures_[t];
        v.code = e.code;
        v.nombre++;
        const bool validation = empreinte(t) % 5 == 0;
        parts[validation]++;
        if (!validation) {
            appris[e.code].exemples++;
            appris[e.code].tournures += v.nombre == 1;
        }
        const auto s = [](const std::string &x) { return json(x).dump(); };
        const auto reponse = std::format(R"({{"code": {}, "target": {}, "urgency": {}}})", s(e.code), s(e.cible), s(e.urgence));
        const auto message = [](const char *role, const std::string &contenu) { return json{{"role", role}, {"content", contenu}}; };
        return {{"part", validation ? "validation" : "entrainement"}, {"tournure", t},
                {"messages", json::array({message("system", consigne), message("user", e.ligne), message("assistant", reponse)})}};
    }

    std::array<long, 2> parts{};
    std::map<std::string, Compte, std::less<>> appris;

private:
    std::unordered_set<std::string> interdites_, lignes_;
    std::unordered_map<std::string, Vue> tournures_;
    long maximum_;
};

std::unordered_set<std::string> du_test(const char *chemin)
{
    std::unordered_set<std::string> formes;
    if (!chemin || !*chemin)
        return formes;
    std::ifstream f(chemin);
    if (!f)
        throw std::runtime_error("jeu de test introuvable");
    for (std::string l; std::getline(f, l);) {
        const json e = json::parse(l);
        const auto ligne = e.at("ligne").get<std::string>();
        if (!ligne.contains(' '))
            throw std::runtime_error("exemple de test sans machine");
        formes.insert(tournure(ligne, e.at("fiche").at("target").get<std::string>()));
    }
    return formes;
}

long entier(const char *nom, long defaut)
{
    const char *v = std::getenv(nom);
    if (!v)
        return defaut;
    const std::string_view s = v;
    const auto [fin, erreur] = std::from_chars(s.begin(), s.end(), defaut);
    if (erreur != std::errc{} || fin != s.end())
        throw std::runtime_error(std::format("{} doit être un entier", nom));
    return defaut;
}

void trier()
{
    Tri tri(du_test(std::getenv("TEST")), entier("MAX", 20));
    const long minimum = entier("MIN", 10);
    long lues = 0;
    std::map<std::string, long> refus;
    for (std::string texte; std::getline(std::cin, texte);) {
        json sortie{{"ligne", ++lues}};
        try {
            sortie.update(tri.garder(texte));
        } catch (const Refus &r) {
            refus[r.code]++;
            sortie["refus"] = r.code;
        }
        std::cout << sortie.dump() << '\n';
    }
    json par_code = json::object();
    bool insuffisant = false, monotone = false;
    for (const auto code : codes) {
        const Compte c = tri.appris[std::string(code)];
        insuffisant |= c.exemples < minimum;
        monotone |= c.tournures < tournures_min;
        par_code[std::string(code)] = {{"exemples", c.exemples}, {"tournures", c.tournures}};
    }
    const long gardees = tri.parts[0] + tri.parts[1];
    const json bilan{{"lues", lues}, {"gardees", gardees}, {"refus", json(refus)}, {"entrainement", tri.parts[0]}, {"validation", tri.parts[1]}, {"codes", par_code},
                     {"etat", !gardees ? "vide" : insuffisant ? "insuffisant" : monotone ? "monotone" : "pret"}};
    std::cout << json{{"bilan", bilan}}.dump() << '\n';
}

} // namespace

int main()
try {
    trier();
} catch (const std::exception &erreur) {
    std::println(stderr, "jeu de test ou réglage illisible : {}", erreur.what());
    return 2;
}
