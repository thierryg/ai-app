// Un relecteur : il lit une modification, interroge un modèle fichier par fichier, et ne garde que les remarques vérifiables (C++23).
#include <curl/curl.h>

#include <algorithm>
#include <array>
#include <charconv>
#include <cstdlib>
#include <expected>
#include <format>
#include <fstream>
#include <iostream>
#include <iterator>
#include <memory>
#include <nlohmann/json.hpp>
#include <optional>
#include <print>
#include <ranges>
#include <set>
#include <stdexcept>
#include <string>
#include <string_view>
#include <utility>
#include <vector>

using json = nlohmann::ordered_json;
using namespace std::string_view_literals;

constexpr std::array gravites{"bloquant"sv, "important"sv, "mineur"sv};
constexpr std::array secrets{"secret"sv, "token"sv, "password"sv, "motdepasse"sv, "mot_de_passe"sv, "api_key"sv, "cle_api"sv};

struct Illisible : std::runtime_error {
    using std::runtime_error::runtime_error;
};

struct Ligne {
    char signe;
    long numero;  // Dans la nouvelle version ; 0 pour une ligne disparue.
    std::string texte;
};

struct Fichier {
    std::string nom;
    std::vector<Ligne> lignes;
};

struct Remarque {
    std::string fichier;
    long ligne;
    std::ptrdiff_t gravite;
    std::string probleme, scenario, source;
};

static std::string variable(const char* nom, const char* defaut = "") {
    const char* valeur = std::getenv(nom);
    return valeur && *valeur ? valeur : defaut;
}

static std::ptrdiff_t rang(std::string_view gravite) { return std::ranges::find(gravites, gravite) - gravites.begin(); }

static std::string_view tailler(std::string_view texte) {
    const auto debut = texte.find_first_not_of(" \t\r\n");
    return debut == texte.npos ? ""sv : texte.substr(debut, texte.find_last_not_of(" \t\r\n") - debut + 1);
}

// ---- Lire la modification ----

static std::optional<long> nombre(std::string_view& texte) {
    long lu = 0;
    const auto [fin, erreur] = std::from_chars(texte.data(), texte.data() + texte.size(), lu);
    if (erreur != std::errc{} || lu < 0) return {};
    texte.remove_prefix(fin - texte.data());
    return lu;
}

static bool passer(std::string_view& texte, std::string_view attendu) {
    if (!texte.starts_with(attendu)) return false;
    texte.remove_prefix(attendu.size());
    return true;
}

// « @@ -a,b +c,d @@ » donne {b, c, d}. Une longueur absente vaut une ligne.
static std::optional<std::array<long, 3>> entete(std::string_view l) {
    if (!passer(l, "@@ -") || !nombre(l)) return {};
    const auto ancien = passer(l, ",") ? nombre(l) : 1;
    if (!passer(l, " +")) return {};
    const auto debut = nombre(l);
    const auto nouveau = passer(l, ",") ? nombre(l) : 1;
    if (!ancien || !debut || !nouveau || !l.starts_with(" @@")) return {};
    return std::array{*ancien, *debut, *nouveau};
}

// Suit les compteurs de « @@ », pas l'apparence des lignes.
static std::vector<Fichier> lire(const std::string& texte) {
    std::vector<Fichier> fichiers;
    bool ouvert = false;
    long ancien = 0, nouveau = 0, numero = 0, n = 0;
    for (const auto morceau : std::views::split(texte, '\n')) {
        const std::string_view l(morceau.begin(), morceau.end());
        ++n;
        if (ancien > 0 || nouveau > 0) {
            const char signe = l.empty() ? '\0' : l[0];
            if (signe == '\\') continue;  // « \ No newline at end of file »
            if (!"+- "sv.contains(signe) || (signe == '+' && !nouveau) || (signe == '-' && !ancien)) throw Illisible(std::format("ligne {} : modification coupée", n));
            if (ouvert) fichiers.back().lignes.push_back({signe, signe == '-' ? 0 : numero, std::string(l.substr(1))});
            ancien -= signe != '+', nouveau -= signe != '-', numero += signe != '-';
        } else if (l.starts_with("+++ ")) {
            auto nom = l.substr(4, l.find('\t') == l.npos ? l.npos : l.find('\t') - 4);
            ouvert = nom != "/dev/null";  // Un fichier supprimé n'a plus rien à relire.
            if (nom.starts_with("b/")) nom.remove_prefix(2);
            if (ouvert) fichiers.push_back({std::string(nom), {}});
        } else if (const auto trouve = entete(l)) {
            if (!ouvert && fichiers.empty() && !texte.contains("+++ ")) throw Illisible(std::format("ligne {} : aucun nom de fichier", n));
            std::tie(ancien, numero, nouveau) = std::tuple_cat(*trouve);
        }
    }
    if (ancien > 0 || nouveau > 0) throw Illisible("modification coupée");
    return fichiers;
}

// Rend le texte sans son secret, s'il en contient un. Ce qui part chez un fournisseur ne revient pas.
static std::optional<std::string> masquer(const std::string& texte) {
    std::string bas = texte;
    std::ranges::transform(bas, bas.begin(), [](char c) { return c >= 'A' && c <= 'Z' ? static_cast<char>(c + 32) : c; });
    auto debut = texte.npos;
    for (const auto s : secrets)
        if (const auto i = bas.find(s); i != bas.npos) debut = std::min(debut, i + s.size());
    if (debut == texte.npos || (debut = texte.find_first_of("=:", debut)) == texte.npos) return {};
    debut = texte.find_first_not_of(' ', debut + 1);
    if (debut == texte.npos || (texte[debut] != '"' && texte[debut] != '\'')) return {};
    const auto fin = texte.find(texte[debut], debut + 1);
    if (fin == texte.npos) return {};
    const auto lettres = std::ranges::count_if(texte.substr(debut + 1, fin - debut - 1), [](char c) { return (c & 0xC0) != 0x80; });
    if (lettres < 8) return {};
    return texte.substr(0, debut + 1) + "***" + texte.substr(fin);
}

static bool ignore(const std::string& nom, const json& motifs) {
    return std::ranges::any_of(motifs, [&](const json& motif) {
        const auto m = motif.get<std::string>();
        return m.starts_with('*') ? nom.ends_with(m.substr(1)) : m.ends_with('*') ? nom.starts_with(m.substr(0, m.size() - 1)) : nom == m;
    });
}

// ---- Interroger ----

static std::size_t recevoir(char* octets, std::size_t unite, std::size_t nombre, void* recu) {
    static_cast<std::string*>(recu)->append(octets, unite * nombre);
    return unite * nombre;
}

// Rend le code HTTP, ou 0 si le serveur est injoignable.
static long envoyer(const std::string& corps, std::string& recu) {
    const std::unique_ptr<CURL, decltype(&curl_easy_cleanup)> client(curl_easy_init(), curl_easy_cleanup);
    curl_slist* liste = curl_slist_append(nullptr, "Content-Type: application/json");
    if (const auto cle = variable("LLM_API_KEY"); !cle.empty()) liste = curl_slist_append(liste, ("Authorization: Bearer " + cle).c_str());
    const std::unique_ptr<curl_slist, decltype(&curl_slist_free_all)> entetes(liste, curl_slist_free_all);
    const auto adresse = variable("LLM_BASE_URL") + "/chat/completions";
    curl_easy_setopt(client.get(), CURLOPT_URL, adresse.c_str());
    curl_easy_setopt(client.get(), CURLOPT_HTTPHEADER, entetes.get());
    curl_easy_setopt(client.get(), CURLOPT_POSTFIELDS, corps.c_str());
    curl_easy_setopt(client.get(), CURLOPT_WRITEFUNCTION, recevoir);
    curl_easy_setopt(client.get(), CURLOPT_WRITEDATA, &recu);
    curl_easy_setopt(client.get(), CURLOPT_TIMEOUT, 120L);
    long code = 0;
    if (curl_easy_perform(client.get()) == CURLE_OK) curl_easy_getinfo(client.get(), CURLINFO_RESPONSE_CODE, &code);
    return code;
}

// Rend les remarques brutes, ou une raison. Un second essai si le serveur est occupé, jamais trois.
static std::expected<json, std::string> demander(const json& regles, const Fichier& f, int& appels) {
    auto demande = "Fichier : " + f.nom;
    for (const auto& [signe, numero, texte] : f.lignes) demande += std::format("\n{} {:>4}| {}", signe, numero ? std::to_string(numero) : "", texte);
    const json corps = {{"model", variable("LLM_MODEL", "faux-llm-1")}, {"temperature", 0}, {"max_tokens", regles.at("jetons")},
                        {"response_format", {{"type", "json_schema"}, {"json_schema", {{"name", "revue"}, {"strict", true}, {"schema", regles.at("schema")}}}}},
                        {"messages", {{{"role", "system"}, {"content", regles.at("consigne")}}, {{"role", "user"}, {"content", demande}}}}};
    std::string raison;
    for (int essai = 1; essai <= 2; ++essai) {
        ++appels;
        std::string recu;
        const long code = envoyer(corps.dump(-1, ' ', false, json::error_handler_t::replace), recu);
        if (code == 200) try {
                const json choix = json::parse(recu).at("choices").at(0);
                if (choix.at("finish_reason") != "stop") return std::unexpected("réponse coupée");
                const json remarques = json::parse(choix.at("message").at("content").get<std::string>()).at("remarques");
                if (!remarques.is_array()) return std::unexpected("réponse illisible");
                return remarques;
            } catch (const json::exception&) {
                return std::unexpected("réponse illisible");
            }
        raison = code ? std::format("HTTP {}", code) : "serveur injoignable";
        if (code && code != 429 && code < 500) break;
    }
    return std::unexpected(raison);
}

// ---- Vérifier : une remarque se mérite ----

// Rend la raison d'écarter la remarque, ou une chaîne vide. Le numéro de ligne est corrigé au passage.
static std::string verifier(const json& regles, const json& brute, const std::vector<Ligne>& lignes, Remarque& r) {
    const auto champ = [&](const char* nom) { return brute.is_object() && brute.contains(nom) ? brute[nom] : json(); };
    const auto [ligne, citation, probleme, scenario, gravite] = std::array{champ("ligne"), champ("citation"), champ("probleme"), champ("scenario"), champ("gravite")};
    r.ligne = ligne.is_number_integer() ? ligne.get<long>() : 0;
    if (!r.ligne || !citation.is_string() || !probleme.is_string() || !scenario.is_string() || !gravite.is_string()) return "mal formée";
    r.gravite = rang(gravite.get<std::string>()), r.probleme = probleme, r.scenario = scenario, r.source = "modele";
    if (r.gravite == std::ssize(gravites)) return "mal formée";
    if (tailler(r.scenario).empty()) return "sans scénario";  // « Ce serait mieux autrement » n'est pas un défaut.
    const std::string brut = citation;
    const auto cherchee = tailler(brut);
    std::vector<long> places;
    for (const auto& l : lignes)
        if (l.signe != '-' && !cherchee.empty() && l.texte.contains(cherchee)) places.push_back(l.numero);
    if (!std::ranges::contains(places, r.ligne)) {  // Les modèles comptent mal, mais recopient bien : la citation corrige le numéro.
        if (places.size() != 1) return places.empty() ? "citation introuvable" : "citation ambiguë";
        r.ligne = places[0];
    }
    return r.gravite > rang(regles.at("gravite_min").get<std::string>()) ? "sous le seuil" : "";
}

static json relire(const json& regles, const std::string& texte) {
    std::vector<Remarque> gardees;
    json ecartees = json::array(), non_relus = json::array(), finales = json::array();
    int appels = 0;
    for (auto& f : lire(texte)) {
        if (ignore(f.nom, regles.at("ignorer"))) continue;
        for (auto& l : f.lignes)
            if (auto propre = masquer(l.texte)) {
                l.texte = std::move(*propre);
                // Une règle suffit : on ne demande pas à un modèle ce qu'un programme sait.
                if (l.signe == '+') gardees.push_back({f.nom, l.numero, 0, "secret écrit dans le code", "quiconque lit le dépôt peut s'en servir", "regle"});
            }
        if (std::ranges::all_of(f.lignes, [](const Ligne& l) { return l.signe == ' '; })) continue;
        const auto brutes = demander(regles, f, appels);
        if (!brutes) {
            non_relus.push_back({{"fichier", f.nom}, {"raison", brutes.error()}});
            continue;
        }
        for (const auto& brute : *brutes) {
            Remarque r{f.nom, 0, 0, "", "", ""};
            if (const auto raison = verifier(regles, brute, f.lignes, r); raison.empty()) gardees.push_back(r);
            else ecartees.push_back({{"fichier", f.nom}, {"ligne", r.ligne}, {"raison", raison}});
        }
    }
    std::ranges::stable_sort(gardees, {}, [](const Remarque& r) { return std::tie(r.gravite, r.fichier, r.ligne); });
    std::set<std::pair<std::string, long>> vues;
    bool bloque = false;
    for (const auto& r : gardees) {
        const bool nouvelle = vues.insert({r.fichier, r.ligne}).second;
        const bool trop = finales.size() >= regles.at("maximum").get<std::size_t>() && r.gravite > 0;
        if (!nouvelle || trop) {
            ecartees.push_back({{"fichier", r.fichier}, {"ligne", r.ligne}, {"raison", nouvelle ? "au-delà du maximum" : "doublon"}});
            continue;
        }
        bloque |= r.gravite == 0;
        finales.push_back({{"fichier", r.fichier}, {"ligne", r.ligne}, {"gravite", gravites[r.gravite]}, {"probleme", r.probleme}, {"scenario", r.scenario}, {"source", r.source}});
    }
    const auto verdict = bloque ? "bloquer" : !non_relus.empty() ? "incomplet" : !finales.empty() ? "commenter" : "rien";
    return {{"verdict", verdict}, {"remarques", finales}, {"ecartees", ecartees}, {"non_relus", non_relus}, {"appels", appels}};
}

int main() {
    curl_global_init(CURL_GLOBAL_DEFAULT);
    int code = 2;
    try {
        std::ifstream source(variable("REGLES"));
        const json regles = json::parse(source);
        const std::string texte(std::istreambuf_iterator<char>(std::cin), {});
        const json bilan = relire(regles, texte);
        std::println("{}", bilan.dump(-1, ' ', false, json::error_handler_t::replace));
        code = bilan["verdict"] == "bloquer" || bilan["verdict"] == "incomplet";
    } catch (const std::exception& e) {
        std::println(stderr, "{}", e.what());
    }
    curl_global_cleanup();
    return code;
}
