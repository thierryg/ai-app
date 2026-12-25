// La recette d'un projet : chaque exigence a-t-elle une preuve, récente, mesurée sur la version que l'on livre ?
// Lit le dossier en JSON sur l'entrée standard. Rend une ligne par exigence, menace et décision, puis le verdict.
#include <algorithm>
#include <chrono>
#include <cstdint>
#include <expected>
#include <format>
#include <functional>
#include <iostream>
#include <iterator>
#include <map>
#include <nlohmann/json.hpp>
#include <optional>
#include <print>
#include <string>
#include <utility>
#include <vector>

using json = nlohmann::json;
using sortie = nlohmann::ordered_json;                             // Garde l'ordre des champs ; json les trie.
using std::string, std::vector, std::optional;
using entier = std::int64_t;
namespace rg = std::ranges;

constexpr entier GRAVE = 15;                                       // Vraisemblance x gravité : au-delà, personne ne peut accepter seul.

struct Refus : std::runtime_error {
    using std::runtime_error::runtime_error;
};

using Test = std::function<bool(const json &)>;
using Regles = vector<std::pair<string, Test>>;
using Connus = std::map<string, std::map<string, const json *>>;

static bool texte(const json &v) { return v.is_string() && !v.get_ref<const string &>().empty(); }
static bool texte_ou_rien(const json &v) { return v.is_null() || v.is_string(); }
static Test borne(entier bas, entier haut)
{
    return [=](const json &v) { return v.is_number_integer() && v >= bas && v <= haut; };
}
static Test parmi(vector<string> choix)
{
    return [=](const json &v) { return v.is_string() && rg::contains(choix, v.get<string>()); };
}
static Test liste(Test juste, bool vide)
{
    return [=](const json &v) { return v.is_array() && (vide || !v.empty()) && rg::all_of(v, juste); };
}

static optional<std::chrono::sys_days> jour(const json &v)
{
    if (!v.is_string())
        return {};
    const auto &s = v.get_ref<const string &>();
    const auto chiffre = [](char c) { return c >= '0' && c <= '9'; };
    if (s.size() != 10)
        return {};
    for (std::size_t i = 0; i < 10; i++)
        if (i == 4 || i == 7 ? s[i] != '-' : !chiffre(s[i]))
            return {};
    const std::chrono::year_month_day d{std::chrono::year{std::stoi(s)}, std::chrono::month(unsigned(std::stoi(s.substr(5)))), std::chrono::day(unsigned(std::stoi(s.substr(8))))};
    return d.ok() && int(d.year()) > 0 ? optional{std::chrono::sys_days{d}} : std::nullopt;       // ok() connaît les années bissextiles.
}
static bool date(const json &v) { return jour(v).has_value(); }

struct Genre {
    string nom;
    Regles regles;
    string cite, dans;                                             // Le champ qui désigne autre chose, et la liste où le chercher.
};

static const Regles GLOBALES = {{"commit", texte}, {"jour", date}, {"validite_jours", borne(0, 3650)}};
static const vector<Genre> GENRES = {
    {"preuves", {{"id", texte}, {"commit", texte}, {"jour", date}, {"calcul", parmi({"p50", "p95", "max", "min", "somme", "part"})}, {"valeurs", liste(borne(0, 1'000'000'000'000), false)}}, "", ""},
    {"exigences", {{"id", texte}, {"bloquante", [](const json &v) { return v.is_boolean(); }}, {"sens", parmi({"max", "min"})}, {"seuil", borne(0, 1'000'000'000'000'000)}, {"preuve", texte_ou_rien}}, "preuve", "preuves"},
    {"menaces", {{"id", texte}, {"vraisemblance", borne(1, 5)}, {"gravite", borne(1, 5)}, {"exigence", texte_ou_rien}, {"acceptee_par", texte_ou_rien}}, "exigence", "exigences"},
    {"decisions", {{"id", texte}, {"ecartes", liste(texte, true)}, {"exigences", liste(texte, true)}}, "exigences", "exigences"}};

static void champs(const json &o, const Regles &regles, const string &ou)
{
    if (!o.is_object())
        throw Refus(std::format("champ invalide : {}", ou.substr(0, ou.size() - 1)));
    for (const auto &[nom, juste] : regles)
        if (!o.contains(nom) || !juste(o[nom]))
            throw Refus(std::format("champ invalide : {}{}", ou, nom));
}

// Le premier défaut arrête tout : un dossier mal rempli ne reçoit pas de note.
static Connus controler(const json &dossier)
{
    if (!dossier.is_object())
        throw Refus("illisible");
    champs(dossier, GLOBALES, "");
    Connus connus;
    for (const auto &g : GENRES) {
        if (!dossier.contains(g.nom) || !dossier[g.nom].is_array())
            throw Refus(std::format("champ invalide : {}", g.nom));
        auto &vus = connus[g.nom];
        for (std::size_t i = 0; const json &o : dossier[g.nom]) {
            champs(o, g.regles, std::format("{}[{}].", g.nom, i++));
            const auto id = o["id"].get<string>();
            if (vus.contains(id))
                throw Refus(std::format("double : {}", id));
            if (!g.cite.empty()) {
                const json cibles = o[g.cite].is_array() ? o[g.cite] : json::array({o[g.cite]});
                for (const json &c : cibles)
                    if (!c.is_null() && !connus[g.dans].contains(c.get<string>()))
                        throw Refus(std::format("inconnu : {}", c.get<string>()));
            }
            vus[id] = &o;
        }
    }
    if (connus["exigences"].empty())
        throw Refus("aucune exigence");
    return connus;
}

static entier mesurer(const string &calcul, vector<entier> v)
{
    rg::sort(v);
    const auto n = v.size();
    if (calcul == "somme")
        return rg::fold_left(v, entier{0}, std::plus{});
    if (calcul == "part")                                          // Pour mille : combien de valeurs ne sont pas nulles.
        return 1000 * entier(rg::count_if(v, [](entier x) { return x > 0; })) / entier(n);
    const auto rang = calcul == "min" ? 1 : calcul == "max" ? n : calcul == "p50" ? (n + 1) / 2 : (95 * n + 99) / 100;
    return v[rang - 1];
}

struct Avis {
    string etat;
    optional<entier> mesure;
    string raison;
};

// L'état d'une exigence, la mesure, et la raison. L'ordre compte : une preuve périmée n'est pas lue.
static Avis juger(const json &e, const json &dossier, const Connus &connus)
{
    if (e["preuve"].is_null())
        return {"sans preuve", {}, "aucune preuve"};
    const json &p = *connus.at("preuves").at(e["preuve"].get<string>());
    if (p["commit"] != dossier["commit"])
        return {"périmée", {}, std::format("mesurée sur {}", p["commit"].get<string>())};
    const auto age = (*jour(dossier["jour"]) - *jour(p["jour"])).count();
    if (age < 0)
        return {"périmée", {}, "datée du futur"};
    if (age > dossier["validite_jours"].get<entier>())
        return {"périmée", {}, std::format("mesurée il y a {} jours", age)};
    const auto calcul = p["calcul"].get<string>();
    if (calcul == "p95" && p["valeurs"].size() < 20)               // Sur cinq mesures, « 95 % » est simplement la plus grande.
        return {"sans preuve", {}, std::format("20 mesures au moins, {} reçues", p["valeurs"].size())};
    const auto m = mesurer(calcul, p["valeurs"].get<vector<entier>>()), seuil = e["seuil"].get<entier>();
    const bool max = e["sens"] == "max";
    return {(max ? m <= seuil : m >= seuil) ? "tenue" : "manquée", m, std::format("attendu : {} au {}", seuil, max ? "plus" : "moins")};
}

static vector<sortie> recevoir(const json &dossier)
{
    const Connus connus = controler(dossier);
    vector<sortie> lignes;
    vector<string> reste;
    std::map<string, string> etats;
    bool refus = false;
    int ouvertes = 0;
    const auto noter = [&](const json &o, bool bon, sortie ligne) {
        lignes.push_back(std::move(ligne));
        if (!bon)
            reste.push_back(o["id"]);
    };
    const auto tenue = [&](const json &id) { return id.is_string() && etats.contains(id.get<string>()) && etats[id.get<string>()] == "tenue"; };
    for (const json &e : dossier["exigences"]) {
        const Avis a = juger(e, dossier, connus);
        etats[e["id"]] = a.etat;
        refus |= a.etat == "manquée" && e["bloquante"];
        noter(e, a.etat == "tenue", {{"exigence", e["id"]}, {"etat", a.etat}, {"mesure", a.mesure ? sortie(*a.mesure) : sortie(nullptr)}, {"raison", a.raison}});
    }
    for (const json &m : dossier["menaces"]) {
        const entier risque = m["vraisemblance"].get<entier>() * m["gravite"].get<entier>();
        const string etat = tenue(m["exigence"]) ? "couverte" : texte(m["acceptee_par"]) && risque < GRAVE ? "acceptée" : "ouverte";
        ouvertes += etat == "ouverte";
        refus |= etat == "ouverte" && risque >= GRAVE;
        noter(m, etat != "ouverte", {{"menace", m["id"]}, {"risque", risque}, {"etat", etat}});
    }
    for (const json &d : dossier["decisions"]) {
        const string etat = d["ecartes"].empty() ? "sans alternative" : !d["exigences"].empty() && rg::all_of(d["exigences"], tenue) ? "étayée" : "à revoir";
        noter(d, etat == "étayée", {{"decision", d["id"]}, {"etat", etat}});
    }
    const auto tenues = rg::count(etats, "tenue", [](const auto &x) { return x.second; });
    lignes.push_back({{"verdict", refus ? "refusé" : reste.empty() ? "recevable" : "à compléter"}, {"tenues", tenues}, {"exigences", etats.size()}, {"ouvertes", ouvertes}, {"reste", reste}});
    return lignes;
}

int main()
{
    const string entree{std::istreambuf_iterator<char>(std::cin), {}};
    int code = 2;
    vector<sortie> lignes;
    try {
        lignes = recevoir(json::parse(entree, nullptr, false));       // Sans exception : un texte illisible donne une valeur « discarded ».
        code = lignes.back()["verdict"] == "recevable" ? 0 : 1;
    } catch (const Refus &e) {
        lignes = {{{"erreur", e.what()}}};
    }
    for (const auto &l : lignes)
        std::println("{}", l.dump());
    return code;
}
