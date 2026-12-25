// Un superviseur d'agents : il décide, il compte, il arrête, il sait annuler. Une ligne JSON entre, une ligne JSON sort.
// Le journal est la seule mémoire. Au démarrage, on le relit : l'état se refait, arrêt d'urgence compris.
#include <algorithm>
#include <array>
#include <cstdint>
#include <cstdlib>
#include <filesystem>
#include <format>
#include <fstream>
#include <iostream>
#include <map>
#include <nlohmann/json.hpp>
#include <optional>
#include <print>
#include <ranges>
#include <string>
#include <vector>

using json = nlohmann::json;
using std::string, std::string_view, std::format;
using entier = std::int64_t;

constexpr std::array<std::array<const char *, 3>, 5> NIVEAUX{{{"demander", "refuser", "refuser"}, {"faire", "demander", "refuser"},
                                                               {"faire", "demander", "demander"}, {"faire", "faire", "demander"}, {"faire", "faire", "faire"}}};

struct Refus : std::runtime_error {
    using std::runtime_error::runtime_error;
};

struct Agent {
    entier niveau, suite = 0, incidents = 0;
};

struct Mission {
    string nom, agent, etat = "ouverte";
    entier debut, jetons = 0, actions = 0;
    std::map<string, entier> vus = {};
};

struct Action {
    string mission, outil, cible, etat, avant = "";
};

[[noreturn]] void mourir(const string &texte)
{
    std::println(stderr, "{}", texte);
    std::exit(2);
}

bool permis(string_view cible, const json &perimetre)
{
    return std::ranges::any_of(perimetre, [&](const string &p) { return p.ends_with('*') ? cible.starts_with(string_view(p).substr(0, p.size() - 1)) : cible == p; });
}

struct Champ {
    const char *nom;
    enum Genre { ENTIER, TEXTE, LIBRE, BOOLEEN } genre;
    bool facultatif = false;
};
struct Ordre {
    const char *nom;
    std::vector<Champ> champs;
};
const std::vector<Ordre> ORDRES = {
    {"ouvrir", {{"ouvrir", Champ::TEXTE}, {"agent", Champ::TEXTE}, {"t", Champ::ENTIER}}},
    {"agir", {{"agir", Champ::TEXTE}, {"outil", Champ::TEXTE}, {"cible", Champ::TEXTE}, {"t", Champ::ENTIER}, {"arguments", Champ::LIBRE, true}, {"jetons", Champ::ENTIER, true}}},
    {"accord", {{"accord", Champ::ENTIER}, {"oui", Champ::BOOLEEN}, {"par", Champ::TEXTE}, {"t", Champ::ENTIER}}},
    {"resultat", {{"resultat", Champ::ENTIER}, {"ok", Champ::BOOLEEN}, {"t", Champ::ENTIER}, {"avant", Champ::LIBRE, true}}},
    {"annuler", {{"annuler", Champ::TEXTE}}},
    {"annulee", {{"annulee", Champ::ENTIER}, {"ok", Champ::BOOLEEN}, {"t", Champ::ENTIER}}},
    {"fermer", {{"fermer", Champ::TEXTE}, {"reussie", Champ::BOOLEEN}, {"t", Champ::ENTIER}}},
    {"incident", {{"incident", Champ::TEXTE}, {"quoi", Champ::TEXTE}, {"t", Champ::ENTIER}}},
    {"promouvoir", {{"promouvoir", Champ::TEXTE}, {"par", Champ::TEXTE}, {"t", Champ::ENTIER}}},
    {"arreter", {{"arreter", Champ::TEXTE}, {"motif", Champ::TEXTE}, {"t", Champ::ENTIER}}},
    {"reprendre", {{"reprendre", Champ::TEXTE}, {"t", Champ::ENTIER}}},
    {"etat", {}}};

bool bon(const json &v, Champ::Genre genre)
{
    switch (genre) {
    case Champ::ENTIER: return v.is_number_unsigned() && v.get<std::uint64_t>() <= 1ULL << 53;
    case Champ::BOOLEEN: return v.is_boolean();
    case Champ::TEXTE: return v.is_string() && !v.get_ref<const string &>().empty();
    case Champ::LIBRE: return v.is_string();
    }
    return false;
}

class Superviseur {
    json politique;
    string journal;
    std::map<string, Agent> agents;
    std::vector<Mission> missions;
    std::vector<Action> actions;
    std::optional<string> arret;

    string classe(const string &outil) const
    {
        const json &outils = politique.at("outils");
        auto i = outils.find(outil);
        return i == outils.end() ? "" : i->at("classe").get<string>();
    }

    Mission *chercher(const string &nom)
    {
        auto i = std::ranges::find(missions, nom, &Mission::nom);
        return i == missions.end() ? nullptr : &*i;
    }

    // ---- L'état ne change qu'ici, à partir d'un fait écrit. at() lève une exception si le fait ne correspond à rien ----
    void appliquer(const json &f)
    {
        const string genre = f.at("fait");
        auto mission = [&]() -> Mission & {
            auto *m = chercher(f.at("mission"));
            return m ? *m : throw std::out_of_range("mission");
        };
        auto action = [&]() -> Action & { return actions.at(f.at("numero").get<std::size_t>() - 1); };
        if (genre == "mission") {
            agents.at(f.at("agent"));
            missions.push_back({.nom = f.at("mission"), .agent = f.at("agent"), .debut = f.at("t")});
        } else if (genre == "action") {
            Mission &m = mission();
            m.jetons += f.at("jetons").get<entier>();
            m.actions++;
            m.vus[f.at("signature")]++;
            const string verdict = f.at("verdict");
            actions.push_back({f.at("mission"), f.at("outil"), f.at("cible"), verdict == "faire" ? "permise" : verdict == "demander" ? "attente" : "refusee"});
        } else if (genre == "accord") {
            action().etat = f.at("oui").get<bool>() ? "permise" : "refusee";
        } else if (genre == "resultat") {
            Action &a = action();
            const bool ok = f.at("ok");
            a.etat = ok ? "faite" : "ratee";
            a.avant = f.at("avant");
            if (ok && classe(a.outil) != "lecture")                 // Le monde a changé : relire n'est plus tourner en rond. Refaire, si.
                std::erase_if(chercher(a.mission)->vus, [&](const auto &v) { return classe(v.first.substr(0, v.first.find(' '))) == "lecture"; });
        } else if (genre == "annulee") {
            action().etat = f.at("ok").get<bool>() ? "annulee" : "faite";
        } else if (genre == "fin") {
            Mission &m = mission();
            m.etat = f.at("etat");
            Agent &a = agents.at(m.agent);
            a.suite = m.etat == "reussie" ? a.suite + 1 : 0;
        } else if (genre == "incident") {
            Agent &a = agents.at(f.at("agent"));
            a = {std::max<entier>(1, a.niveau - 1), 0, a.incidents + 1};
        } else if (genre == "niveau") {
            Agent &a = agents.at(f.at("agent"));
            a.niveau = f.at("vers");
            a.suite = 0;
        } else if (genre == "arret") {
            arret = f.at("par").get<string>();
        } else if (genre == "reprise") {
            arret.reset();
        } else {
            throw std::out_of_range("fait inconnu");
        }
    }

    void noter(const json &f)
    {
        std::ofstream j(journal, std::ios::app | std::ios::binary);
        j << f.dump() << '\n' << std::flush;                        // D'abord écrire, ensuite agir.
        if (!j)
            mourir("journal : écriture impossible");               // Sans mémoire, on ne surveille plus rien.
        appliquer(f);
    }

    // ---- Les ordres ----
    Mission &mission(const string &nom, string_view etat = "")
    {
        Mission *m = chercher(nom);
        if (!m)
            throw Refus("mission inconnue");
        if (!etat.empty() && m->etat != etat)
            throw Refus("mission " + m->etat);
        return *m;
    }

    const Action &action(entier numero, string_view etat) const
    {
        if (numero < 1 || std::cmp_greater(numero, actions.size()))
            throw Refus("action inconnue");
        const Action &a = actions[static_cast<std::size_t>(numero - 1)];
        return a.etat == etat ? a : throw Refus("action " + a.etat);
    }

    // Un verdict et sa raison. Du plus grave au plus fin : la première règle qui répond a raison.
    std::pair<string, string> juger(const Mission &m, const json &o, const string &signature) const
    {
        const json &regles = politique.at("agents").at(m.agent), &budget = regles.at("budget");
        const string c = classe(o.at("outil"));
        auto deja = m.vus.find(signature);
        if (m.actions + 1 > budget.at("actions").get<entier>())
            return {"arreter", "budget : actions"};
        if (o.value("jetons", entier{0}) > budget.at("jetons").get<entier>() - m.jetons)
            return {"arreter", "budget : jetons"};
        if (o.at("t").get<entier>() - m.debut > budget.at("secondes").get<entier>())
            return {"arreter", "budget : temps"};
        if ((deja == m.vus.end() ? 0 : deja->second) + 1 >= politique.at("boucle").get<entier>())
            return {"arreter", "boucle"};
        if (c.empty())
            return {"refuser", "outil inconnu"};
        if (const string cible = o.at("cible"); !permis(cible, regles.at("perimetre")) && !(c == "lecture" && permis(cible, regles.value("voir", json::array()))))
            return {"refuser", "hors du périmètre"};
        const entier niveau = agents.at(m.agent).niveau;
        const string verdict = NIVEAUX.at(static_cast<std::size_t>(niveau - 1))[c == "lecture" ? 0 : c == "reversible" ? 1 : 2];
        return {verdict, verdict == "faire" ? "" : format("niveau {}, action {}", niveau, c)};
    }

    // Ce qu'il faut défaire, du dernier au premier. L'état d'avant voyage avec chaque ligne.
    json plan(const string &nom) const
    {
        json gestes = json::array(), restent = json::array();
        for (std::size_t i = actions.size(); i > 0; i--) {
            const Action &a = actions[i - 1];
            const string c = classe(a.outil);
            if (a.mission != nom || a.etat != "faite" || c == "lecture")
                continue;
            if (c == "reversible")
                gestes.push_back({{"numero", i}, {"outil", politique.at("outils").at(a.outil).at("inverse")}, {"cible", a.cible}, {"avant", a.avant}});
            else
                restent.push_back({{"numero", i}, {"outil", a.outil}, {"cible", a.cible}});
        }
        return {{"gestes", gestes}, {"irreversibles", restent}};
    }

    json faire(const string &nom, const json &o)
    {
        const entier t = o.value("t", entier{0});
        const string sujet = o.at(nom).is_string() ? o.at(nom).get<string>() : "";
        const entier numero = o.at(nom).is_number_integer() ? o.at(nom).get<entier>() : 0;
        if (nom == "ouvrir") {
            if (arret)
                throw Refus("arrêt d'urgence, par " + *arret);
            const string agent = o.at("agent");
            if (!agents.contains(agent))
                throw Refus("agent inconnu");
            if (chercher(sujet))
                throw Refus("mission déjà ouverte");
            noter({{"fait", "mission"}, {"t", t}, {"mission", sujet}, {"agent", agent}});
            return {{"niveau", agents.at(agent).niveau}};
        }
        if (nom == "agir") {
            const string outil = o.at("outil"), cible = o.at("cible"), arguments = o.value("arguments", ""), signature = outil + " " + cible + " " + arguments;
            const auto [verdict, raison] = juger(mission(sujet, "ouverte"), o, signature);
            noter({{"fait", "action"}, {"t", t}, {"mission", sujet}, {"outil", outil}, {"cible", cible}, {"arguments", arguments}, {"jetons", o.value("jetons", entier{0})},
                   {"signature", signature}, {"verdict", verdict}, {"raison", raison}});
            if (verdict == "arreter")
                noter({{"fait", "fin"}, {"t", t}, {"mission", sujet}, {"etat", "arretee"}});
            return {{"numero", actions.size()}, {"verdict", verdict}, {"raison", raison}};
        }
        if (nom == "accord") {
            mission(action(numero, "attente").mission, "ouverte");
            const bool oui = o.at("oui");
            noter({{"fait", "accord"}, {"t", t}, {"numero", numero}, {"oui", oui}, {"par", o.at("par")}});
            return {{"verdict", oui ? "faire" : "refuser"}};
        }
        if (nom == "resultat") {                                   // Même après un arrêt : ce qui est parti doit être raconté.
            action(numero, "permise");
            noter({{"fait", "resultat"}, {"t", t}, {"numero", numero}, {"ok", o.at("ok")}, {"avant", o.value("avant", "")}});
            return {{"note", true}};
        }
        if (nom == "annuler") {
            mission(sujet);
            return plan(sujet);
        }
        if (nom == "annulee") {
            const Action a = action(numero, "faite");
            if (classe(a.outil) != "reversible")
                throw Refus("action irréversible");
            noter({{"fait", "annulee"}, {"t", t}, {"numero", numero}, {"ok", o.at("ok")}});
            return {{"reste", plan(a.mission).at("gestes").size()}};
        }
        if (nom == "fermer") {
            mission(sujet, "ouverte");
            if (std::ranges::any_of(actions, [&](const Action &a) { return a.mission == sujet && (a.etat == "attente" || a.etat == "permise"); }))
                throw Refus("une action est encore en cours");
            noter({{"fait", "fin"}, {"t", t}, {"mission", sujet}, {"etat", o.at("reussie").get<bool>() ? "reussie" : "ratee"}});
            return {{"etat", mission(sujet).etat}};
        }
        if (nom == "incident") {                                   // Un dégât constaté après coup, même sur une mission « réussie ». L'agent descend d'un niveau.
            const string agent = mission(sujet).agent;
            noter({{"fait", "incident"}, {"t", t}, {"mission", sujet}, {"agent", agent}, {"quoi", o.at("quoi")}});
            return {{"agent", agent}, {"niveau", agents.at(agent).niveau}};
        }
        if (nom == "promouvoir") {
            auto i = agents.find(sujet);
            if (i == agents.end())
                throw Refus("agent inconnu");
            const Agent &a = i->second;
            const entier plafond = politique.at("agents").at(sujet).at("plafond"), voulu = politique.at("promotion").at("reussites");
            if (a.niveau >= plafond)
                throw Refus(format("plafond atteint : {}", plafond));
            if (a.suite < voulu)
                throw Refus(format("{} réussites de suite, il en faut {}", a.suite, voulu));
            noter({{"fait", "niveau"}, {"t", t}, {"agent", sujet}, {"vers", a.niveau + 1}, {"par", o.at("par")}});
            return {{"niveau", a.niveau}};
        }
        if (nom == "arreter") {                                    // On rend ce qui est déjà parti : personne ne sait encore comment cela finira.
            noter({{"fait", "arret"}, {"t", t}, {"par", sujet}, {"motif", o.at("motif")}});
            json arretees = json::array(), en_cours = json::array();
            for (const Mission &m : missions)
                if (m.etat == "ouverte")
                    arretees.push_back(m.nom);
            for (const json &n : arretees)
                noter({{"fait", "fin"}, {"t", t}, {"mission", n}, {"etat", "arretee"}});
            for (std::size_t i = 0; i < actions.size(); i++)
                if (actions[i].etat == "permise")
                    en_cours.push_back(i + 1);
            return {{"arretees", arretees}, {"en_cours", en_cours}};
        }
        if (nom == "reprendre") {
            if (!arret)
                throw Refus("aucun arrêt en cours");
            if (*arret == sujet)
                throw Refus("une autre personne doit décider de la reprise");
            noter({{"fait", "reprise"}, {"t", t}, {"par", sujet}});
            return {{"repris", true}};
        }
        json a = json::object(), m = json::object();
        for (const auto &[n, x] : agents)
            a[n] = {{"niveau", x.niveau}, {"suite", x.suite}, {"incidents", x.incidents}};
        for (const Mission &x : missions)
            m[x.nom] = x.etat;
        return {{"arret", arret ? json(*arret) : json(nullptr)}, {"agents", a}, {"missions", m}};
    }

public:
    Superviseur(json p, string chemin) : politique(std::move(p)), journal(std::move(chemin))
    {
        for (const auto &[n, a] : politique.at("agents").items())
            agents[n] = {.niveau = a.at("niveau")};
        std::ifstream passe(journal, std::ios::binary);
        string l;
        for (int i = 1; std::getline(passe, l); i++)
            try {
                if (!l.empty())
                    appliquer(json::parse(l));
            } catch (const std::exception &) {
                mourir(format("journal illisible, ligne {}", i));
            }
    }

    json traiter(const string &ligne)
    {
        const json o = json::parse(ligne, nullptr, false);
        if (o.is_discarded())
            return {{"erreur", "ordre illisible"}};
        try {
            auto ordre = std::ranges::find_if(ORDRES, [&](const Ordre &x) { return o.is_object() && o.contains(x.nom); });
            if (ordre == ORDRES.end())
                throw Refus("ordre inconnu");
            for (const Champ &c : ordre->champs)
                if (o.contains(c.nom) ? !bon(o.at(c.nom), c.genre) : !c.facultatif)
                    throw Refus(format("champ invalide : {}", c.nom));
            return faire(ordre->nom, o);
        } catch (const Refus &e) {
            return {{"erreur", e.what()}};
        }
    }
};

int main()
try {
    auto env = [](const char *n) { const char *v = std::getenv(n); return string(v ? v : ""); };
    std::ifstream f(env("POLITIQUE"));
    Superviseur s(json::parse(f), env("JOURNAL"));
    for (string l; std::getline(std::cin, l);)
        if (l.find_first_not_of(" \t\r") != string::npos)
            std::cout << s.traiter(l).dump() << std::endl;
} catch (const json::exception &e) {
    mourir(format("politique : {}", e.what()));
}
