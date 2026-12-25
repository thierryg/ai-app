// Le service de prévision : une demande par ligne, une réponse par ligne, puis un bilan.
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdlib>
#include <fstream>
#include <iostream>
#include <map>
#include <numeric>
#include <print>
#include <stdexcept>
#include <string>
#include <vector>

#include <nlohmann/json.hpp>

using json = nlohmann::json;

namespace {

constexpr double seuil_regle = 90, horizon = 7, plancher = 1e-4, psi_alerte = 0.25, refus_alerte = 0.05;
constexpr std::size_t fenetre = 8, assez = 200, projection = 5;
constexpr std::array roles{"base", "journaux", "sauvegardes", "fichiers"};
const std::vector<std::string> noms{"utilise", "pente_1", "pente_7", "hausse_max", "ecrit_pct", "projection",
                                    "role_base", "role_journaux", "role_sauvegardes", "role_fichiers"};

// La demande ne respecte pas le contrat. Mieux vaut le dire que prévoir faux.
struct Refus { std::string code; };

struct Mesure { double jour, utilise, ecrit; };
struct Demande { std::string disque, role; double capacite; std::vector<Mesure> m; };

const json &champ(const json &objet, const char *cle, bool (json::*genre)() const noexcept)
{
    const auto trouve = objet.find(cle);
    if (trouve == objet.end() || !((*trouve).*genre)())
        throw Refus{"champ"};
    return *trouve;
}

double nombre(const json &objet, const char *cle)
{
    const double v = champ(objet, cle, &json::is_number).get<double>();
    return std::isfinite(v) ? v : throw Refus{"champ"};
}

// Du texte à une demande vérifiée. Le premier défaut trouvé est annoncé.
Demande lire(const std::string &ligne)
{
    const json d = json::parse(ligne, nullptr, false);
    if (!d.is_object())
        throw Refus{"json"};
    Demande r{champ(d, "disque", &json::is_string), champ(d, "role", &json::is_string), nombre(d, "capacite_gio"), {}};
    for (const json &x : champ(d, "mesures", &json::is_array)) {
        if (!x.is_object())
            throw Refus{"champ"};
        r.m.emplace_back(nombre(x, "jour"), nombre(x, "utilise_pct"), nombre(x, "ecrit_gio"));
    }
    if (r.disque.empty() || std::ranges::any_of(r.m, [](const Mesure &x) { return x.jour != std::trunc(x.jour); }))
        throw Refus{"champ"};
    if (!std::ranges::contains(roles, r.role))
        throw Refus{"role"};
    if (r.m.size() < fenetre)
        throw Refus{"historique"};
    r.m.erase(r.m.begin(), r.m.end() - fenetre);
    if (std::ranges::adjacent_find(r.m, [](const Mesure &a, const Mesure &b) { return b.jour != a.jour + 1; }) != r.m.end())
        throw Refus{"trou"};
    if (r.capacite <= 0 || std::ranges::any_of(r.m, [](const Mesure &x) { return x.utilise < 0 || x.utilise > 100 || x.ecrit < 0; }))
        throw Refus{"valeur"};
    if (std::ranges::all_of(r.m, [](const Mesure &x) { return x.utilise <= 1; }))
        throw Refus{"unite"};
    return r;
}

std::vector<double> variables(const Demande &d)
{
    double hausse = -INFINITY, ecrit = 0;
    for (std::size_t i = 1; i < fenetre; i++) {
        hausse = std::max(hausse, d.m[i].utilise - d.m[i - 1].utilise);
        ecrit += d.m[i].ecrit;
    }
    ecrit = ecrit / (fenetre - 1) * 100 / d.capacite;
    const double dernier = d.m.back().utilise;
    std::vector<double> x{dernier, dernier - d.m[fenetre - 2].utilise, (dernier - d.m.front().utilise) / (fenetre - 1), hausse, ecrit, dernier + horizon * ecrit};
    for (const char *r : roles)
        x.push_back(d.role == r);
    return x;
}

struct Arbre { std::vector<int> variable, gauche, droite; std::vector<double> seuil, valeur; };
struct Suivie { std::size_t place; std::vector<double> bornes, parts; std::vector<std::size_t> compte; };

struct Modele {
    std::string version;
    double depart, pas, seuil;
    std::vector<Arbre> arbres;
    std::map<std::string, Suivie> suivies;

    explicit Modele(const std::string &chemin)
    {
        std::ifstream f(chemin);
        const json m = json::parse(f);
        if (m.at("format") != 1 || m.at("variables").get<std::vector<std::string>>() != noms)
            throw std::runtime_error("ce modèle attend d'autres variables que ce programme");
        version = m.at("version"), depart = m.at("depart"), pas = m.at("pas"), seuil = m.at("seuil");
        for (const json &a : m.at("arbres")) {
            arbres.push_back({a.at("variable"), a.at("gauche"), a.at("droite"), a.at("seuil"), a.at("valeur")});
            verifier(arbres.back());
        }
        for (const auto &[nom, r] : m.at("reference").items()) {
            const auto place = std::ranges::find(noms, nom);
            Suivie s{static_cast<std::size_t>(place - noms.begin()), r.at("bornes"), r.at("parts"), {}};
            if (place == noms.end() || s.parts.size() != s.bornes.size() + 1)
                throw std::runtime_error("référence impossible");
            s.compte.resize(s.parts.size());
            suivies.emplace(nom, std::move(s));
        }
    }

    double probabilite(const std::vector<double> &x) const
    {
        double somme = depart;
        for (const Arbre &a : arbres) {
            std::size_t n = 0;
            while (a.variable[n] >= 0) // scikit-learn compare des nombres de 32 bits.
                n = static_cast<float>(x[a.variable[n]]) <= a.seuil[n] ? a.gauche[n] : a.droite[n];
            somme += pas * a.valeur[n];
        }
        return somme >= 0 ? 1 / (1 + std::exp(-somme)) : std::exp(somme) / (1 + std::exp(somme));
    }

private:
    static void verifier(const Arbre &a)
    {
        const int taille = static_cast<int>(a.variable.size());
        const auto pareil = [&](const auto &c) { return std::ssize(c) == taille; };
        if (!taille || !pareil(a.gauche) || !pareil(a.droite) || !pareil(a.seuil) || !pareil(a.valeur))
            throw std::runtime_error("arbre incomplet");
        for (int n = 0; n < taille; n++) {
            const auto apres = [&](int suivant) { return suivant > n && suivant < taille; };
            if (a.variable[n] >= std::ssize(noms) || (a.variable[n] >= 0 && !(apres(a.gauche[n]) && apres(a.droite[n]))))
                throw std::runtime_error("arbre impossible");
        }
    }
};

double psi(const Suivie &s, std::size_t total)
{
    double ecart = 0;
    for (std::size_t i = 0; i < s.parts.size(); i++) {
        const double a = std::max(s.parts[i], plancher), r = std::max(static_cast<double>(s.compte[i]) / total, plancher);
        ecart += (r - a) * std::log(r / a);
    }
    return ecart;
}

void ecrire(const json &objet)
{
    std::cout << objet.dump(-1, ' ', false, json::error_handler_t::replace) << std::endl;
}

void servir(Modele &modele)
{
    std::size_t lues = 0, acceptees = 0, alertes = 0;
    std::map<std::string, std::size_t> refus;
    for (std::string ligne; std::getline(std::cin, ligne);) {
        if (ligne.find_first_not_of(" \t\r") == std::string::npos)
            continue;
        lues++;
        try {
            const Demande d = lire(ligne);
            const auto x = variables(d);
            const double p = modele.probabilite(x);
            acceptees++;
            alertes += p >= modele.seuil;
            for (auto &[_, s] : modele.suivies)
                s.compte[std::ranges::lower_bound(s.bornes, x[s.place]) - s.bornes.begin()]++;
            ecrire({{"disque", d.disque}, {"probabilite", p}, {"alerte", p >= modele.seuil}, {"regle", x[projection] >= seuil_regle}, {"version", modele.version}});
        } catch (const Refus &r) {
            refus[r.code]++;
            ecrire({{"refus", r.code}, {"ligne", lues}});
        }
    }
    json derive = json::object();
    double pire = 0;
    if (acceptees)
        for (const auto &[nom, s] : modele.suivies) {
            const double ecart = psi(s, acceptees);
            derive[nom] = ecart;
            pire = std::max(pire, ecart);
        }
    const char *etat = !lues ? "vide" : lues - acceptees > refus_alerte * lues ? "contrat" : acceptees < assez ? "trop_peu" : pire >= psi_alerte ? "derive" : "stable";
    ecrire({{"bilan", {{"lues", lues}, {"acceptees", acceptees}, {"alertes", alertes}, {"refus", json(refus)}, {"psi", derive}, {"etat", etat}, {"version", modele.version}}}});
}

} // namespace

int main()
try {
    const char *chemin = std::getenv("MODELE");
    Modele modele(chemin ? chemin : "modele.json");
    servir(modele);
} catch (const std::exception &erreur) {
    std::println(stderr, "modèle refusé : {}", erreur.what());
    return 2;
}
