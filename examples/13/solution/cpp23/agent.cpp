// Un agent borné, sans framework : une machine à états, un journal, et une fin que le programme vérifie (C++23).
#include <curl/curl.h>

#include <algorithm>
#include <chrono>
#include <cstdlib>
#include <format>
#include <fstream>
#include <iostream>
#include <map>
#include <memory>
#include <nlohmann/json.hpp>
#include <print>
#include <ranges>
#include <set>
#include <stdexcept>
#include <string>
#include <tuple>
#include <utility>
#include <vector>

using json = nlohmann::ordered_json;
using Horloge = std::chrono::steady_clock;

constexpr int repetitions = 3, erreurs_max = 3, refus_max = 2;

// La mission s'arrête. L'état dit pourquoi : budget, boucle, echec ou erreur.
struct Arret : std::runtime_error {
    std::string etat;
    Arret(std::string e, const std::string& raison) : std::runtime_error(raison), etat(std::move(e)) {}
};

static std::string variable(const char* nom, const char* defaut = "") {
    const char* valeur = std::getenv(nom);
    return valeur && *valeur ? valeur : defaut;
}

// Rend la chaîne d'un champ, ou une chaîne vide : un modèle peut oublier un champ, ou en changer le type.
static std::string texte(const json& objet, const char* nom) {
    return objet.is_object() && objet.contains(nom) && objet[nom].is_string() ? objet[nom].get<std::string>() : "";
}

static std::size_t recevoir(char* octets, std::size_t unite, std::size_t nombre, void* recu) {
    static_cast<std::string*>(recu)->append(octets, unite * nombre);
    return unite * nombre;
}

static json envoyer(const std::string& adresse, const std::string& corps = "") {
    std::string recu;
    const std::unique_ptr<CURL, decltype(&curl_easy_cleanup)> client(curl_easy_init(), curl_easy_cleanup);
    curl_slist* liste = curl_slist_append(nullptr, "Content-Type: application/json");
    if (const auto cle = variable("LLM_API_KEY"); !cle.empty() && adresse.starts_with(variable("LLM_BASE_URL")))
        liste = curl_slist_append(liste, ("Authorization: Bearer " + cle).c_str());
    const std::unique_ptr<curl_slist, decltype(&curl_slist_free_all)> entetes(liste, curl_slist_free_all);
    curl_easy_setopt(client.get(), CURLOPT_URL, adresse.c_str());
    curl_easy_setopt(client.get(), CURLOPT_HTTPHEADER, entetes.get());
    if (!corps.empty()) curl_easy_setopt(client.get(), CURLOPT_POSTFIELDS, corps.c_str());
    curl_easy_setopt(client.get(), CURLOPT_WRITEFUNCTION, recevoir);
    curl_easy_setopt(client.get(), CURLOPT_WRITEDATA, &recu);
    curl_easy_setopt(client.get(), CURLOPT_TIMEOUT, 120L);
    long code = 0;
    if (const auto erreur = curl_easy_perform(client.get())) throw std::runtime_error(curl_easy_strerror(erreur));
    curl_easy_getinfo(client.get(), CURLINFO_RESPONSE_CODE, &code);
    if (code != 200) throw std::runtime_error(std::format("HTTP {}", code));
    return json::parse(recu);
}

class Mission {
public:
    Mission(const json& regles, const json& demande)
        : regles_(regles), tache_(texte(demande, "tache")), mode_(texte(demande, "mode")),
          budget_(demande.value("budget", json::object())) {
        messages_.push_back({{"role", "system"}, {"content", regles.at("consigne")}});
        messages_.push_back({{"role", "user"}, {"content", tache_}});
    }

    json rendre() {
        std::string etat, reponse;
        try {
            const json fin = conduire();
            etat = texte(fin, "issue"), reponse = texte(fin, "compte_rendu");
        } catch (const Arret& arret) {
            etat = arret.etat, reponse = arret.what();
        } catch (const std::exception& e) {
            etat = "erreur", reponse = e.what();
        }
        return {{"etat", etat}, {"reponse", reponse}, {"tours", tours_}, {"jetons", jetons_}, {"plan", plan_}, {"journal", journal_}};
    }

private:
    const json& regles_;  // Consignes et schémas, communs aux sept langages.
    std::string tache_, mode_;
    json budget_;
    Horloge::time_point debut_ = Horloge::now();
    int tours_ = 0, refus_ = 0;
    long jetons_ = 0;
    json plan_ = json::array(), journal_ = json::array(), messages_ = json::array(), contrats_ = json::array();
    std::set<std::string> effets_, a_verifier_;  // a_verifier_ : services touchés, pas encore relus en marche.
    std::map<std::tuple<std::string, std::string, std::string, int>, int> vus_;
    int changements_ = 0;  // Réparations réussies depuis le début.

    void noter(const std::string& etat, const json& details) {
        json ligne = {{"tour", tours_}, {"etat", etat}};
        ligne.update(details);
        journal_.push_back(std::move(ligne));
    }

    // ---- Le modèle, et le budget contrôlé avant chaque appel ----

    json appeler(const json& messages, const char* option, const json& valeur) {
        if (tours_ >= budget_.value("tours", 12)) throw Arret("budget", std::format("{} tours", tours_));
        if (jetons_ >= budget_.value("jetons", 40000L)) throw Arret("budget", std::format("{} jetons", jetons_));
        if (Horloge::now() - debut_ >= std::chrono::seconds(budget_.value("secondes", 120))) throw Arret("budget", "durée dépassée");
        ++tours_;
        const json corps = {{"model", variable("LLM_MODEL", "faux-llm-1")}, {"messages", messages}, {"temperature", 0}, {"max_tokens", 700}, {option, valeur}};
        const json reponse = envoyer(variable("LLM_BASE_URL") + "/chat/completions", corps.dump());
        if (reponse.contains("usage")) jetons_ += reponse["usage"].value("total_tokens", 0L);
        const json& choix = reponse.at("choices").at(0);
        const auto raison = texte(choix, "finish_reason");
        if (raison != "stop" && raison != "tool_calls") throw Arret("erreur", "réponse incomplète (" + raison + ")");
        return choix.at("message");
    }

    json structurer(const char* consigne, const std::string& demande, const char* schema) {
        const json messages = {{{"role", "system"}, {"content", regles_.at(consigne)}}, {{"role", "user"}, {"content", demande}}};
        const json format = {{"type", "json_schema"}, {"json_schema", {{"name", "reponse"}, {"strict", true}, {"schema", regles_.at(schema)}}}};
        return json::parse(texte(appeler(messages, "response_format", format), "content"));
    }

    // ---- Les états ----

    void planifier() {
        std::string outils, etapes;
        for (const auto& c : contrats_) outils += std::format("- {} : {}\n", texte(c["function"], "name"), texte(c["function"], "description"));
        plan_ = structurer("plan", "Outils :\n" + outils + "\nMission : " + tache_, "schema_plan").at("etapes");
        noter("planifier", {{"etapes", plan_.size()}});
        int numero = 0;
        for (const auto& etape : plan_) etapes += std::format("\n{}. {}", ++numero, etape.get<std::string>());
        messages_[1]["content"] = tache_ + "\n\nPlan proposé, à adapter selon ce que tu constates :" + etapes;
    }

    std::pair<std::string, bool> agir(const json& appel) {
        const auto nom = texte(appel.at("function"), "name"), brut = texte(appel.at("function"), "arguments");
        json arguments = json::parse(brut, nullptr, false), resultat;  // Sans exception : « discarded » si illisible.
        const bool lisible = !arguments.is_discarded();
        if (!lisible) arguments = json::object();
        if (std::ranges::none_of(contrats_, [&](const json& c) { return texte(c["function"], "name") == nom; }))
            resultat = {{"erreur", "outil inconnu"}, {"conseil", "Utilisez un outil de la liste."}};
        else if (!lisible)
            resultat = {{"erreur", "les arguments ne sont pas du JSON"}, {"conseil", "Envoyez un objet."}, {"invalide", true}};
        else
            resultat = envoyer(variable("OUTILS_URL") + "/outils/" + nom, arguments.dump());
        const bool reussi = !resultat.contains("erreur");
        noter("agir", {{"outil", nom}, {"arguments", arguments}, {"statut", reussi ? "ok" : "erreur"}});
        const auto service = texte(arguments, "service");
        const bool effet = effets_.contains(nom);
        if (effet && !resultat.contains("invalide")) a_verifier_.insert(service);  // Un appel refusé n'a rien touché.
        else if (nom == "lire_etat" && reussi && texte(resultat.at("resultat"), "etat") == "en marche") a_verifier_.erase(service);
        if (effet && reussi) ++changements_;
        const auto contenu = resultat.dump();
        // Une lecture refaite après une réparation n'est pas une répétition : le monde a changé.
        if (++vus_[{nom, brut, contenu, effet ? 0 : changements_}] == repetitions)
            throw Arret("boucle", std::format("{} répété {} fois, avec le même résultat", nom, repetitions));
        return {contenu, reussi};
    }

    // Le modèle dit avoir fini. Ce contrôle ne lui demande pas son avis : il relit le journal.
    std::string verifier(const json& fin) const {
        const auto issue = texte(fin, "issue");
        if ((issue != "resolu" && issue != "impossible" && issue != "information") || texte(fin, "compte_rendu").empty())
            return "issue ou compte_rendu manquant";
        if (issue != "resolu" || a_verifier_.empty()) return "";
        const auto noms = a_verifier_ | std::views::join_with(std::string(", ")) | std::ranges::to<std::string>();
        return "rien ne prouve que " + noms + " fonctionne : appelle lire_etat, puis répare ou termine avec « impossible »";
    }

    std::string critiquer(const json& fin) {
        std::string lignes;
        for (const auto& ligne : journal_) lignes += ligne.dump() + "\n";
        const json avis = structurer("critique", "Demande : " + tache_ + "\n\nJournal :\n" + lignes + "\nCompte rendu : " + fin.dump(), "schema_critique");
        const bool accepte = avis.value("accepte", false);
        noter("critiquer", {{"statut", accepte ? "accepte" : "refuse"}});
        if (accepte) return "";
        const auto manque = texte(avis, "manque");
        return manque.empty() ? "travail refusé par la relecture" : manque;
    }

    void refuser(const std::string& raison) {
        noter("refuser", {{"raison", raison}});
        if (++refus_ > refus_max) throw Arret("echec", "fin refusée : " + raison);
    }

    // ---- La boucle ----

    json conduire() {
        for (json contrat : envoyer(variable("OUTILS_URL") + "/outils")) {
            if (contrat.value("effet", false)) effets_.insert(texte(contrat["function"], "name"));
            contrat.erase("effet");
            contrats_.push_back(std::move(contrat));
        }
        if (mode_ == "plan") planifier();
        json outils = contrats_;
        outils.push_back(regles_.at("terminer"));
        int erreurs = 0;
        bool relu = mode_ != "critique";
        while (true) {
            const json message = appeler(messages_, "tools", outils);
            messages_.push_back(message);
            const json appels = message.contains("tool_calls") && message["tool_calls"].is_array() ? message["tool_calls"] : json::array();
            if (appels.empty()) {  // Du texte sans outil : ce n'est pas une fin.
                refuser("aucun outil appelé");
                messages_.push_back({{"role", "user"}, {"content", "Continue avec un outil, ou appelle « terminer »."}});
            }
            for (const auto& appel : appels) {
                std::string contenu;
                if (texte(appel.at("function"), "name") != "terminer") {
                    bool reussi = false;
                    std::tie(contenu, reussi) = agir(appel);
                    erreurs = reussi ? 0 : erreurs + 1;
                    if (erreurs == erreurs_max) throw Arret("echec", std::format("{} erreurs d'outil de suite", erreurs_max));
                } else {
                    const json fin = json::parse(texte(appel["function"], "arguments"), nullptr, false);
                    auto manque = verifier(fin);
                    if (manque.empty() && !std::exchange(relu, true)) manque = critiquer(fin);
                    if (manque.empty()) {
                        noter("terminer", {{"statut", fin["issue"]}});
                        return fin;
                    }
                    refuser(manque);
                    contenu = json{{"erreur", "mission non terminée"}, {"conseil", manque}}.dump();
                }
                messages_.push_back({{"role", "tool"}, {"tool_call_id", appel.at("id")}, {"content", contenu}});
            }
        }
    }
};

int main(int argc, char** argv) {
    std::ifstream fichier(argc == 2 ? argv[1] : "");
    const json regles = json::parse(fichier, nullptr, false);
    if (regles.is_discarded()) {
        std::print(stderr, "erreur : règles illisibles\n");
        return 2;
    }
    curl_global_init(CURL_GLOBAL_DEFAULT);
    for (std::string ligne; std::getline(std::cin, ligne);) {
        const json demande = json::parse(ligne, nullptr, false);
        std::println("{}", Mission(regles, demande.is_object() ? demande : json::object()).rendre().dump());
    }
    curl_global_cleanup();
}
