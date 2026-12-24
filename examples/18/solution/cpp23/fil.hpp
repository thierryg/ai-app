// Une conversation, et l'exécution en cours. Une seule à la fois.
#pragma once
#include "monde.hpp"

#include <condition_variable>
#include <iostream>
#include <optional>

/// Les événements d'une exécution. On y ajoute, on n'y change rien : chaque lecteur avance à son rythme.
class Execution {
    std::mutex verrou;
    std::condition_variable change;
    std::vector<std::string> lignes;
    bool finie = false;
public:
    explicit Execution(std::vector<std::string> l = {}, bool f = false) : lignes(std::move(l)), finie(f) {}

    void emettre(const std::string& genre, json champs) {
        const std::scoped_lock garde(verrou);
        champs["type"] = genre;
        champs["timestamp"] = maintenant();
        champs["metadata"] = {{"seq", lignes.size()}};
        lignes.push_back(champs.dump());
        change.notify_all();
    }

    void finir() {
        const std::scoped_lock garde(verrou);
        finie = true;
        change.notify_all();
    }

    json tout() {
        const std::scoped_lock garde(verrou);
        json t = json::array();
        for (const auto& l : lignes) t.push_back(json::parse(l));
        return t;
    }

    /// Tout depuis le début, puis la suite. Un retardataire voit exactement la même chose que les autres.
    void diffuser(const std::function<bool(const std::string&)>& envoyer) {
        for (std::size_t rang = 0;;) {
            std::unique_lock garde(verrou);
            change.wait_for(garde, 15s, [&] { return lignes.size() > rang || finie; });
            std::string morceau;
            for (; rang < lignes.size(); ++rang) morceau += "data: " + lignes[rang] + "\n\n";
            const bool fini = finie;
            garde.unlock();                                      // Jamais de verrou pendant un envoi : un lecteur lent bloquerait l'agent.
            if (morceau.empty() && !fini) morceau = ": toujours la\n\n";    // Un commentaire, pour que personne ne coupe une ligne muette.
            if (!envoyer(morceau) || fini) return;               // Le lecteur est parti ? L'exécution, elle, continue.
        }
    }
};

struct Annule {};

class Fil {
    std::vector<std::pair<std::string, json>> ouverts;
    const std::filesystem::path fichier;
public:
    const std::string ident;
    std::mutex verrou;                                           // Protège actif, arret, attente, reprise et execution entre deux demandes.
    bool actif = false;
    std::stop_source arret;
    std::shared_ptr<Execution> execution;
    json attente = json::array(), reprise;                       // « reprise » : les dernières décisions reçues, pour reconnaître un double envoi.
    json messages = json::array(), etat{{"tour", 0}, {"lectures", json::array()}, {"actions", json::array()}};
    std::string par;
    long long entree = 0, sortie = 0;

    Fil(std::string i, std::filesystem::path f) : fichier(std::move(f)), ident(std::move(i)) {
        std::vector<std::string> lignes;
        if (std::ifstream lu(fichier); lu) {
            const auto g = json::parse(lu);
            messages = g.at("messages");
            etat = g.at("etat");
            attente = g.at("attente");
            reprise = g.at("reprise");
            for (const auto& e : g.at("evenements")) lignes.push_back(e.dump());
        }
        execution = std::make_shared<Execution>(std::move(lignes), true);
    }

    /// Sur le disque d'abord. Le fil n'est disponible qu'ensuite.
    void ranger() {
        const std::filesystem::path brouillon = fichier.string() + ".tmp";
        std::ofstream(brouillon) << json{{"messages", messages}, {"etat", etat}, {"attente", attente}, {"reprise", reprise}, {"evenements", execution->tout()}};
        std::error_code erreur;
        std::filesystem::rename(brouillon, fichier, erreur);     // L'ancien fichier ou le nouveau, jamais une moitié.
        if (erreur) std::cerr << "conversation non gardée : " << erreur.message() << std::endl;
        const std::scoped_lock garde(verrou);
        actif = false;
        execution->finir();
    }

    void annuler() {
        const std::scoped_lock garde(verrou);
        if (!actif) throw Refus(409, "aucune exécution en cours");
        arret.request_stop();                                    // L'appel au modèle surveille cette demande : il coupe la connexion, et le calcul s'arrête.
    }
    void verifier_arret() const { if (arret.stop_requested()) throw Annule{}; }

    void emettre(const std::string& genre, json champs) { execution->emettre(genre, std::move(champs)); }

    /// Émet un début, et retient la fin à émettre.
    void ouvrir(const std::string& debut, const std::string& fin, const json& champs) {
        json reste = json::object();
        for (const auto* nom : {"messageId", "toolCallId", "stepName"})
            if (champs.contains(nom)) reste[nom] = champs[nom];
        emettre(debut, champs);
        ouverts.emplace_back(fin, reste);
    }
    bool fermer() {
        if (ouverts.empty()) return false;
        emettre(ouverts.back().first, ouverts.back().second);
        ouverts.pop_back();
        return true;
    }

    void modifier(const std::string& op, const std::string& cle, const json& valeur) {
        if (op == "add") etat[cle].push_back(valeur);
        else etat[cle] = valeur;
        emettre("STATE_DELTA", {{"delta", json::array({{{"op", op}, {"path", "/" + cle + (op == "add" ? "/-" : "")}, {"value", valeur}}})}});
    }

    /// Donne au modèle, et à la page, le résultat d'un appel d'outil.
    void rendre(const std::string& appel, const json& contenu) {
        const json m{{"id", identifiant()}, {"role", "tool"}, {"toolCallId", appel}, {"content", contenu.dump()}};
        messages.push_back(m);
        emettre("TOOL_CALL_RESULT", {{"messageId", m["id"]}, {"toolCallId", appel}, {"content", m["content"]}, {"role", "tool"}});
    }

    /// Un appel sans résultat rendrait la conversation illisible pour le modèle.
    void solder() {
        std::vector<std::string> orphelins;
        for (const auto& m : messages) {
            for (const auto& a : champ(m, "toolCalls")) orphelins.push_back(a.at("id"));
            std::erase(orphelins, chaine(m, "toolCallId"));
        }
        for (const auto& id : orphelins) messages.push_back({{"id", identifiant()}, {"role", "tool"}, {"toolCallId", id}, {"content", "arrêté avant la fin, résultat inconnu"}});
        attente = json::array();
    }
};
