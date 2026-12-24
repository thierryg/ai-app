// Observatoire : choisir un acteur selon un besoin, surveiller l'état des projets.
#include <algorithm>
#include <chrono>
#include <cstdlib>
#include <curl/curl.h>
#include <fstream>
#include <iostream>
#include <map>
#include <memory>
#include <nlohmann/json.hpp>
#include <optional>
#include <print>
#include <ranges>
#include <sstream>
#include <string>
#include <variant>
#include <vector>

using json = nlohmann::ordered_json;    // Garde l'ordre d'écriture des champs.
using Jour = std::chrono::sys_days;
using namespace std::string_literals;

std::string variable(const char* nom, std::string defaut) {
    const char* valeur = std::getenv(nom);
    return valeur && *valeur ? valeur : defaut;
}

json lire(const std::string& chemin) {
    std::ifstream fichier(chemin);
    if (!fichier) throw std::runtime_error("fichier illisible");
    return json::parse(fichier);
}

Jour date(const std::string& texte) {
    std::istringstream flux(texte.substr(0, 10));
    Jour jour;
    if (!(flux >> std::chrono::parse("%F", jour))) throw std::invalid_argument("date");
    return jour;
}

std::optional<std::string> raison_d_ecart(const json& fiche, const json& besoin) {
    const auto etat = fiche.at("etat").get<std::string>(), licence = fiche.at("type_licence").get<std::string>();
    if (std::ranges::contains(std::array{"archivé"s, "arrêté"s, "introuvable"s}, etat)) return "état : " + etat;
    if (besoin.at("licence_libre").get<bool>() && licence != "libre") return "licence : " + licence;
    const auto notes = besoin.at("notes").value(fiche.at("nom").get<std::string>(), json::object());
    for (const auto& critere : besoin.at("poids").get<std::map<std::string, long>>() | std::views::keys)   // map : clés triées.
        if (!notes.contains(critere)) return "note absente : " + critere;
    return std::nullopt;
}

std::pair<json, int> choisir(const json& fiches, const json& besoin) {
    const auto poids = besoin.at("poids").get<std::map<std::string, long>>();
    const long total = std::ranges::fold_left(poids | std::views::values, 0L, std::plus{});
    if (total <= 0) throw std::invalid_argument("la somme des poids doit être positive");
    struct Retenu { std::string nom; long note; };
    std::vector<Retenu> retenus;
    json resultat{{"retenus", json::array()}, {"ecartes", json::array()}};
    for (const auto& fiche : fiches) {
        if (fiche.at("couche") != besoin.at("couche")) continue;
        const auto nom = fiche.at("nom").get<std::string>();
        if (const auto raison = raison_d_ecart(fiche, besoin)) {
            resultat["ecartes"].push_back({{"nom", nom}, {"raison", *raison}});
            continue;
        }
        long somme = 0;
        for (const auto& [critere, p] : poids) somme += p * besoin["notes"][nom].at(critere).get<long>();
        // Note en centièmes, arrondie en calcul entier : même résultat dans tous les langages.
        retenus.push_back({nom, (200 * somme + total) / (2 * total)});
    }
    std::ranges::sort(retenus, [](const auto& a, const auto& b) { return std::tie(b.note, a.nom) < std::tie(a.note, b.nom); });
    for (const auto& r : retenus) resultat["retenus"].push_back({{"nom", r.nom}, {"note", r.note}});
    return {resultat, retenus.empty() ? 1 : 0};
}

// Ce que la forge nous apprend. Le doute est un cas à part entière : std::visit oblige à le traiter.
struct Trouve { std::string nom; bool archive; Jour envoi; };
struct Introuvable {};
struct Refus {};
struct Inconnu {};
using Reponse = std::variant<Trouve, Introuvable, Refus, Inconnu>;
template <class... F> struct Cas : F... { using F::operator()...; };

Reponse interroger(CURL* client, const std::string& base, const std::string& depot, const std::string& jeton) {
    const auto url = std::format("{}/repos/{}", base, depot);
    curl_slist* brut = curl_slist_append(nullptr, "Accept: application/vnd.github+json");
    if (!jeton.empty()) brut = curl_slist_append(brut, ("Authorization: Bearer " + jeton).c_str());
    const std::unique_ptr<curl_slist, decltype(&curl_slist_free_all)> entetes(brut, curl_slist_free_all);
    std::string corps;
    curl_easy_setopt(client, CURLOPT_URL, url.c_str());
    curl_easy_setopt(client, CURLOPT_USERAGENT, "observatoire");
    curl_easy_setopt(client, CURLOPT_HTTPHEADER, entetes.get());
    curl_easy_setopt(client, CURLOPT_FOLLOWLOCATION, 1L);   // Un projet renommé répond 301.
    curl_easy_setopt(client, CURLOPT_TIMEOUT, 10L);
    curl_easy_setopt(client, CURLOPT_WRITEDATA, &corps);
    curl_easy_setopt(client, CURLOPT_WRITEFUNCTION, +[](char* octets, std::size_t un, std::size_t n, void* ou) {
        static_cast<std::string*>(ou)->append(octets, un * n);
        return un * n;
    });
    long code = 0;
    if (curl_easy_perform(client) != CURLE_OK) return Inconnu{};
    curl_easy_getinfo(client, CURLINFO_RESPONSE_CODE, &code);
    if (code == 404) return Introuvable{};
    if (code == 403 || code == 429) return Refus{};
    if (code != 200) return Inconnu{};
    try {
        const auto d = json::parse(corps);
        return Trouve{d.at("full_name"), d.at("archived"), date(d.at("pushed_at"))};
    } catch (const std::exception&) {
        return Inconnu{};
    }
}

bool meme_nom(std::string_view a, std::string_view b) {
    return std::ranges::equal(a, b, {}, [](unsigned char c) { return std::tolower(c); }, [](unsigned char c) { return std::tolower(c); });
}

std::pair<json, int> veiller(const json& fiches, const std::string& base, const std::string& jeton, Jour aujourd_hui, long seuil) {
    const std::unique_ptr<CURL, decltype(&curl_easy_cleanup)> client(curl_easy_init(), curl_easy_cleanup);
    json bilan{{"changements", json::array()}, {"deplaces", json::array()}, {"non_verifies", json::array()}, {"verifies", 0}};
    bool quota_epuise = false;
    for (const auto& fiche : fiches) {
        const auto& lien = fiche.at("depot");
        constexpr std::string_view prefixe = "https://github.com/";
        if (!lien.is_string() || !lien.get_ref<const std::string&>().starts_with(prefixe)) continue;
        const auto depot = lien.get<std::string>().substr(prefixe.size());
        const auto nom = fiche.at("nom").get<std::string>(), avant = fiche.at("etat").get<std::string>();
        const Reponse reponse = quota_epuise ? Refus{} : interroger(client.get(), base, depot, jeton);
        const auto apres = std::visit(Cas{
            [&](const Trouve& d) -> std::optional<std::string> {
                if (!meme_nom(d.nom, depot)) bilan["deplaces"].push_back({{"nom", nom}, {"vers", d.nom}});
                return d.archive ? "archivé" : (aujourd_hui - d.envoi).count() > seuil ? "peu actif" : "actif";
            },
            [](Introuvable) -> std::optional<std::string> { return "introuvable"; },
            [&](Refus) -> std::optional<std::string> { quota_epuise = true; return std::nullopt; },
            [](Inconnu) -> std::optional<std::string> { return std::nullopt; }}, reponse);
        if (!apres) {
            bilan["non_verifies"].push_back(nom);
            continue;
        }
        bilan["verifies"] = bilan["verifies"].get<int>() + 1;
        if (*apres != avant) bilan["changements"].push_back({{"nom", nom}, {"avant", avant}, {"apres", *apres}});
    }
    return {bilan, !bilan["changements"].empty() ? 1 : !bilan["non_verifies"].empty() ? 3 : 0};
}

int main(int nombre, char** brut) {
    const std::vector<std::string> arguments(brut + 1, brut + nombre);
    try {
        std::pair<json, int> resultat;
        if (arguments.size() == 3 && arguments[0] == "choisir") {
            resultat = choisir(lire(arguments[1]), lire(arguments[2]));
        } else if (arguments.size() == 2 && arguments[0] == "veiller") {
            const auto jour = variable("AUJOURD_HUI", "");
            resultat = veiller(lire(arguments[1]), variable("GITHUB_API", "https://api.github.com"), variable("GITHUB_TOKEN", ""),
                               jour.empty() ? std::chrono::floor<std::chrono::days>(std::chrono::system_clock::now()) : date(jour),
                               std::stol(variable("SEUIL_JOURS", "180")));
        } else {
            std::println(stderr, "usage : observatoire choisir CATALOGUE BESOIN | veiller CATALOGUE");
            return 2;
        }
        std::println("{}", resultat.first.dump(1));
        return resultat.second;
    } catch (const std::exception& erreur) {
        std::println(stderr, "entrée invalide : {}", erreur.what());
        return 2;
    }
}
