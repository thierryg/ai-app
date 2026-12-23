// Pose une question à un modèle par l'API « Chat Completions » et affiche la réponse (C++23).
#include <curl/curl.h>

#include <cstdio>
#include <cstdlib>
#include <expected>
#include <format>
#include <memory>
#include <nlohmann/json.hpp>
#include <print>
#include <string>

using json = nlohmann::json;

enum class Famille { usage = 2, reseau = 3, http = 4, reponse = 5 };

struct Echec {
    Famille famille;
    std::string message;
};

struct Reponse {
    std::string texte;
    int entree;
    int sortie;
};

static std::string variable(const char* nom, const char* defaut = "") {
    const char* valeur = std::getenv(nom);
    return valeur && *valeur ? valeur : defaut;
}

static size_t recevoir(char* donnees, size_t taille, size_t nombre, void* sortie) {
    static_cast<std::string*>(sortie)->append(donnees, taille * nombre);
    return taille * nombre;
}

// std::expected rend l'échec visible dans le type de retour, sans exception.
static std::expected<Reponse, Echec> demander(const std::string& base, const std::string& modele,
                                              const std::string& cle, const std::string& question) {
    // unique_ptr appelle la fonction de libération de libcurl sur tous les chemins de sortie.
    std::unique_ptr<CURL, decltype(&curl_easy_cleanup)> client(curl_easy_init(), curl_easy_cleanup);
    curl_slist* liste = curl_slist_append(nullptr, "Content-Type: application/json");
    if (!cle.empty()) liste = curl_slist_append(liste, std::format("Authorization: Bearer {}", cle).c_str());
    std::unique_ptr<curl_slist, decltype(&curl_slist_free_all)> entetes(liste, curl_slist_free_all);

    const std::string url = base + "/chat/completions";
    json requete = {{"model", modele}, {"messages", {{{"role", "user"}, {"content", question}}}}};
    if (const std::string effort = variable("LLM_REASONING_EFFORT"); !effort.empty()) requete["reasoning_effort"] = effort;
    // « replace » évite une exception si la question n'est pas de l'UTF-8 valide.
    const std::string corps = requete.dump(-1, ' ', false, json::error_handler_t::replace);
    std::string contenu;
    curl_easy_setopt(client.get(), CURLOPT_URL, url.c_str());
    curl_easy_setopt(client.get(), CURLOPT_HTTPHEADER, entetes.get());
    curl_easy_setopt(client.get(), CURLOPT_POSTFIELDS, corps.c_str());
    curl_easy_setopt(client.get(), CURLOPT_WRITEFUNCTION, recevoir);
    curl_easy_setopt(client.get(), CURLOPT_WRITEDATA, &contenu);
    curl_easy_setopt(client.get(), CURLOPT_TIMEOUT, 30L);
    if (const CURLcode code = curl_easy_perform(client.get()); code != CURLE_OK) {
        return std::unexpected(Echec{Famille::reseau, std::format("serveur injoignable : {}", curl_easy_strerror(code))});
    }
    long statut = 0;
    curl_easy_getinfo(client.get(), CURLINFO_RESPONSE_CODE, &statut);
    if (statut != 200) {
        return std::unexpected(Echec{Famille::http, std::format("le serveur a répondu HTTP {}", statut)});
    }
    try {
        const json objet = json::parse(contenu);
        const json& usage = objet.at("usage");
        return Reponse{objet.at("choices").at(0).at("message").at("content").get<std::string>(),
                       usage.at("prompt_tokens").get<int>(), usage.at("completion_tokens").get<int>()};
    } catch (const json::exception&) {
        return std::unexpected(Echec{Famille::reponse, "réponse inattendue du serveur"});
    }
}

int main(int argc, char** argv) {
    const std::string base = variable("LLM_BASE_URL");
    const auto reponse = [&]() -> std::expected<Reponse, Echec> {
        if (argc != 2 || base.empty()) {
            return std::unexpected(Echec{Famille::usage, "usage : LLM_BASE_URL=http://hôte/v1 client \"question\""});
        }
        return demander(base, variable("LLM_MODEL", "faux-llm-1"), variable("LLM_API_KEY"), argv[1]);
    }();
    if (!reponse) {
        std::println(stderr, "erreur : {}", reponse.error().message);
        return static_cast<int>(reponse.error().famille);
    }
    std::println("{}", reponse->texte);
    std::println(stderr, "jetons : {} en entrée, {} en sortie", reponse->entree, reponse->sortie);
}
