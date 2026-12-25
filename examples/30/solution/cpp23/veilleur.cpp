// Un veilleur : il apprend l'habitude, voit ce qui s'en écarte, regroupe les alertes, et classe les causes avec leurs preuves.
// Il ne répare rien. Il propose un geste à une personne, ou explique pourquoi il n'en propose pas.
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstdlib>
#include <format>
#include <fstream>
#include <iostream>
#include <map>
#include <nlohmann/json.hpp>
#include <optional>
#include <print>
#include <ranges>
#include <set>
#include <string>
#include <vector>

using json = nlohmann::json;
using std::string, std::format;
using entier = std::int64_t;
namespace rg = std::ranges;

constexpr entier HEURE = 3600, SEMAINE = 7 * 86400;

struct Refus : std::runtime_error {
    using std::runtime_error::runtime_error;
};

struct Reglages {
    double seuil, plancher;
    entier suite, minimum, memoire, fenetre, retard, marge, causes;
};
NLOHMANN_DEFINE_TYPE_NON_INTRUSIVE(Reglages, seuil, plancher, suite, minimum, memoire, fenetre, retard, marge, causes)

struct Maintenance {
    std::vector<string> services;
    entier debut, duree;
};
NLOHMANN_DEFINE_TYPE_NON_INTRUSIVE(Maintenance, services, debut, duree)

struct Runbook {
    string nom, service, alerte, outil;
};
NLOHMANN_DEFINE_TYPE_NON_INTRUSIVE(Runbook, nom, service, alerte, outil)

struct Point {
    entier semaine;
    double v;
};
struct Repere {
    double centre, echelle;
};
struct Serie {
    std::map<entier, std::vector<Point>> cases;
    entier suite = 0, heure = -1;                                  // L'heure pour laquelle le repère a été calculé.
    std::optional<Repere> repere;                                  // Vide : pas assez de passé.
};
struct Incident {
    entier debut, fin, alertes = 0;
    std::map<string, std::map<string, entier>> services = {};      // Service, puis alerte, puis première apparition.

    void noter(const string &service, const string &nom, entier t)
    {
        auto [i, nouveau] = services[service].try_emplace(nom, t);
        i->second = std::min(i->second, t);
    }
};
struct Changement {
    string quoi, service;
    entier t;
};
struct Cause {
    string service;
    entier points;
    std::vector<string> pour, contre;
};
NLOHMANN_DEFINE_TYPE_NON_INTRUSIVE(Cause, service, points, pour, contre)

double mediane(std::vector<double> v)
{
    rg::sort(v);
    const auto m = v.size() / 2;
    return v.size() % 2 ? v[m] : (v[m - 1] + v[m]) / 2;
}

double arrondi(double x) { return std::floor(x * 10 + 0.5) / 10; } // Le même dans tous les langages.

class Veilleur {
    std::map<string, std::vector<string>> services;
    std::map<string, std::set<string>> sous;                       // Tout ce dont un service dépend, de près ou de loin.
    Reglages r;
    std::vector<Maintenance> maintenances;
    std::vector<Runbook> runbooks;
    std::map<std::pair<string, string>, Serie> series;
    std::vector<Incident> incidents;
    std::vector<Changement> changements;
    entier silence = 0, maintenant = 0;

    std::set<string> descendre(const string &service) const
    {
        std::set<string> vus;
        std::vector<string> pile = services.at(service);
        while (!pile.empty()) {
            const string s = std::move(pile.back());
            pile.pop_back();
            const auto &suivants = services.at(s);
            if (vus.insert(s).second)
                pile.insert(pile.end(), suivants.begin(), suivants.end());
        }
        return vus;
    }

    // ---- Détecter : comparer à la même heure de la même journée, les semaines d'avant ----
    // La médiane, et l'écart habituel autour d'elle. Une journée folle ne les déplace presque pas.
    std::optional<Repere> reperer(const std::vector<Point> &points, entier semaine) const
    {
        std::vector<double> passe;
        for (const Point &p : points)
            if (p.semaine >= semaine - r.memoire && p.semaine < semaine)
                passe.push_back(p.v);
        if (passe.empty() || std::cmp_less(passe.size(), r.minimum))
            return std::nullopt;
        const double centre = mediane(passe);
        for (double &x : passe)
            x = std::abs(x - centre);
        return Repere{centre, std::max({1.4826 * mediane(std::move(passe)), r.plancher * std::abs(centre), 0.001})};
    }

    json mesurer(const string &service, const string &mesure, entier t, const json &valeur)
    {
        const double v = valeur;
        const entier heure = t / HEURE, semaine = t / SEMAINE;
        Serie &s = series[{service, mesure}];
        auto &points = s.cases[heure % 168];
        if (s.heure != heure) {
            s.heure = heure;
            s.repere = reperer(points, semaine);
        }
        points.push_back({semaine, v});
        if (!s.repere)                                             // Pas assez de passé : on se tait, plutôt que d'inventer.
            return json::array();
        const double ecart = (v - s.repere->centre) / s.repere->echelle;
        s.suite = std::abs(ecart) >= r.seuil ? s.suite + 1 : 0;
        if (s.suite < r.suite)
            return json::array();
        alerter(service, mesure, t);
        if (s.suite > r.suite)                                     // Déjà dit.
            return json::array();
        return json::array({{{"alerte", mesure}, {"service", service}, {"t", t}, {"v", valeur}, {"attendu", arrondi(s.repere->centre)}, {"ecart", arrondi(ecart)}}});
    }

    // ---- Regrouper ----
    bool en_maintenance(const string &service, entier t) const
    {
        return rg::any_of(maintenances, [&](const Maintenance &m) {
            const entier depuis = ((t - m.debut) % SEMAINE + SEMAINE) % SEMAINE;   // En C++, -1 % 7 vaut -1.
            return depuis < m.duree && rg::contains(m.services, service);
        });
    }

    // L'un dépend de l'autre, ou les deux s'appuient directement sur le même service.
    bool lies(const string &a, const string &b) const
    {
        return a == b || sous.at(a).contains(b) || sous.at(b).contains(a)
            || rg::any_of(services.at(a), [&](const string &s) { return rg::contains(services.at(b), s); });
    }

    void alerter(const string &service, const string &nom, entier t)
    {
        if (en_maintenance(service, t)) {
            silence++;
            return;
        }
        auto proche = [&](const Incident &i) { return t - i.fin <= r.fenetre && rg::any_of(i.services | std::views::keys, [&](const string &s) { return lies(service, s); }); };
        auto i = rg::find_if(incidents, proche);
        if (i == incidents.end()) {
            incidents.push_back({.debut = t, .fin = t});
            i = std::prev(incidents.end());
        } else {
            for (auto autre = std::next(i); autre != incidents.end();) {
                if (!proche(*autre)) {
                    ++autre;
                    continue;
                }
                i->alertes += autre->alertes;                      // Cette alerte fait le pont : c'était le même incident.
                for (const auto &[s, noms] : autre->services)
                    for (const auto &[n, quand] : noms)
                        i->noter(s, n, quand);
                autre = incidents.erase(autre);                    // `i` est avant : il reste valable.
            }
        }
        i->fin = t;
        i->alertes++;
        i->noter(service, nom, t);
    }

    // ---- Chercher la cause : des points, et surtout des raisons ----
    std::vector<Cause> causes(const Incident &i) const
    {
        std::set<string> candidats;
        for (const auto &[s, _] : i.services) {
            candidats.insert(s);
            candidats.insert(sous.at(s).begin(), sous.at(s).end());
        }
        const auto total = std::ssize(i.services);
        std::vector<Cause> resultat;
        for (const string &c : candidats) {
            const entier explique = rg::count_if(i.services | std::views::keys, [&](const string &s) { return s == c || sous.at(s).contains(c); });
            Cause x{c, explique * 100 / total, {format("explique {} services sur {}", explique, total)}, {}};
            if (auto a = i.services.find(c); a != i.services.end()) {
                string noms;
                for (const auto &[n, _] : a->second)
                    noms += (noms.empty() ? "" : ", ") + n;
                x.pour.push_back("en alerte : " + noms);
                x.points += 30;
                if (const entier retard = rg::min(a->second | std::views::values) - i.debut; retard > r.retard) {
                    x.contre.push_back(format("en alerte {} s après le début", retard));
                    x.points -= 20;
                }
            } else {
                x.contre.push_back("aucune alerte sur ce service");
            }
            for (const Changement &h : changements | std::views::reverse) {
                if (h.service != c || h.t < i.debut - HEURE || h.t > i.fin)
                    continue;
                if (h.t <= i.debut) {
                    x.pour.push_back(format("changement {} s avant : {}", i.debut - h.t, h.quoi));
                    x.points += 40;
                } else {
                    x.contre.push_back(format("changement {} s après : {}", h.t - i.debut, h.quoi));
                }
                break;
            }
            resultat.push_back(std::move(x));
        }
        rg::stable_sort(resultat, rg::greater{}, &Cause::points);  // À égalité, l'ordre alphabétique des candidats demeure.
        return resultat;
    }

    // Un geste écrit d'avance, pour une cause qui se détache. Sinon, la raison de ne rien proposer.
    json proposer(const Incident &i, const std::vector<Cause> &c) const
    {
        const string &premiere = c.front().service;
        if (c.size() > 1 && c[0].points - c[1].points < r.marge)
            return {{"raison", format("causes trop proches : {}, {}", premiere, c[1].service)}};
        const auto touche = i.services.find(premiere);
        for (const Runbook &b : runbooks)
            if (b.service == premiere && touche != i.services.end() && touche->second.contains(b.alerte))
                return {{"outil", b.outil}, {"cible", b.service}, {"runbook", b.nom}};
        return {{"raison", "aucun runbook pour " + premiere}};
    }

    json bilan() const
    {
        json liste = json::array();
        for (const Incident &i : incidents) {
            std::vector<Cause> c = causes(i);
            const json action = proposer(i, c);
            if (std::cmp_greater(c.size(), r.causes))
                c.resize(static_cast<std::size_t>(r.causes));
            json noms = json::array();
            for (const auto &[s, _] : i.services)
                noms.push_back(s);
            liste.push_back({{"incident", liste.size() + 1}, {"debut", i.debut}, {"fin", i.fin}, {"ouvert", maintenant - i.fin <= r.fenetre},
                             {"alertes", i.alertes}, {"services", noms}, {"causes", c}, {"action", action}});
        }
        return json::array({{{"incidents", liste}, {"silence", silence}}});
    }

public:
    explicit Veilleur(const json &t)
        : services(t.at("services")), r(t.at("reglages")), maintenances(t.value("maintenances", std::vector<Maintenance>{})), runbooks(t.value("runbooks", std::vector<Runbook>{}))
    {
        for (const auto &[s, _] : services)
            sous[s] = descendre(s);
    }

    json traiter(const string &ligne)
    {
        const json o = json::parse(ligne, nullptr, false);
        if (o.is_discarded())
            throw Refus("illisible");
        constexpr std::array genres{"mesure", "alerte", "changement", "bilan"};
        const auto g = rg::find_if(genres, [&](const char *x) { return o.is_object() && o.contains(x); });
        if (g == genres.end())
            throw Refus("genre inconnu");
        const string genre = *g;
        if (genre == "bilan")
            return bilan();
        if (!o[genre].is_string() || o[genre].get_ref<const string &>().empty())
            throw Refus("champ invalide : " + genre);
        const string nom = o[genre], service = o.contains("service") && o["service"].is_string() ? o["service"].get<string>() : "";
        if (!services.contains(service))
            throw Refus("service inconnu");
        if (!o.contains("t") || !o["t"].is_number_unsigned() || o["t"].get<std::uint64_t>() > 1ULL << 53)
            throw Refus("champ invalide : t");
        if (genre == "mesure" && !(o.contains("v") && o["v"].is_number()))
            throw Refus("champ invalide : v");
        const entier t = o["t"];
        if (t < maintenant)
            throw Refus("temps en arrière");
        maintenant = t;
        if (genre == "mesure")
            return mesurer(service, nom, t, o["v"]);
        if (genre == "alerte")
            alerter(service, nom, t);
        else
            changements.push_back({nom, service, t});
        return json::array();
    }
};

int main()
{
    const char *chemin = std::getenv("TOPOLOGIE");
    std::ifstream f(chemin ? chemin : "");
    if (!f) {
        std::println(stderr, "TOPOLOGIE : fichier illisible");
        return 2;
    }
    Veilleur v(json::parse(f));
    string ligne;
    for (int n = 1; std::getline(std::cin, ligne); n++) {
        if (ligne.find_first_not_of(" \t\r") == string::npos)
            continue;
        json reponses;
        try {
            reponses = v.traiter(ligne);
        } catch (const Refus &e) {
            reponses = json::array({{{"erreur", format("ligne {} : {}", n, e.what())}}});
        }
        for (const json &r : reponses)
            std::cout << r.dump(-1, ' ', false, json::error_handler_t::replace) << '\n';
        std::cout.flush();
    }
}
