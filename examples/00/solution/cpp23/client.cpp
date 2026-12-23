// Pose une question à une API « Chat Completions » et affiche la réponse (C++23, libcurl).
#include <curl/curl.h>

#include <cstdlib>
#include <expected>
#include <memory>
#include <nlohmann/json.hpp>
#include <print>
#include <string>

using json = nlohmann::json;

static size_t recevoir(char* donnees, size_t taille, size_t nombre, void* sortie) {
    static_cast<std::string*>(sortie)->append(donnees, taille * nombre);
    return taille * nombre;
}

// std::expected rend l'échec visible dans le type de retour, sans exception.
static std::expected<std::string, std::string> demander(const std::string& base, const std::string& question) {
    std::unique_ptr<CURL, decltype(&curl_easy_cleanup)> client(curl_easy_init(), curl_easy_cleanup);
    std::unique_ptr<curl_slist, decltype(&curl_slist_free_all)> entetes(
        curl_slist_append(nullptr, "Content-Type: application/json"), curl_slist_free_all);
    if (!client || !entetes) return std::unexpected("initialisation de libcurl impossible");

    const std::string corps =
        json{{"model", "faux-llm-1"}, {"messages", {{{"role", "user"}, {"content", question}}}}}.dump();
    const std::string url = base + "/chat/completions";
    std::string reponse;
    curl_easy_setopt(client.get(), CURLOPT_URL, url.c_str());
    curl_easy_setopt(client.get(), CURLOPT_HTTPHEADER, entetes.get());
    curl_easy_setopt(client.get(), CURLOPT_POSTFIELDS, corps.c_str());
    curl_easy_setopt(client.get(), CURLOPT_WRITEFUNCTION, recevoir);
    curl_easy_setopt(client.get(), CURLOPT_WRITEDATA, &reponse);
    curl_easy_setopt(client.get(), CURLOPT_TIMEOUT, 10L);
    curl_easy_setopt(client.get(), CURLOPT_FAILONERROR, 1L);
    if (const CURLcode code = curl_easy_perform(client.get()); code != CURLE_OK)
        return std::unexpected(curl_easy_strerror(code));

    const json objet = json::parse(reponse, nullptr, false);
    if (objet.is_discarded()) return std::unexpected("réponse JSON invalide");
    return objet.at("choices").at(0).at("message").at("content").get<std::string>();
}

int main(int argc, char** argv) {
    const char* base = std::getenv("LLM_BASE_URL");
    if (argc != 2 || !base) {
        std::println(stderr, "Usage : LLM_BASE_URL=… client \"question\"");
        return 2;
    }
    const auto reponse = demander(base, argv[1]);
    if (!reponse) {
        std::println(stderr, "Erreur : {}", reponse.error());
        return 1;
    }
    std::println("{}", *reponse);
}
