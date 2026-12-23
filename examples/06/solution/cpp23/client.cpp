// Client de discussion portable : flux, reprise prudente, sortie validée, deux formats d'API (C++23).
#include <curl/curl.h>

#include <charconv>
#include <chrono>
#include <cmath>
#include <cstdlib>
#include <expected>
#include <fstream>
#include <functional>
#include <iostream>
#include <iterator>
#include <memory>
#include <nlohmann/json.hpp>
#include <optional>
#include <print>
#include <random>
#include <set>
#include <string>
#include <string_view>
#include <thread>
#include <utility>
#include <vector>

using json = nlohmann::ordered_json;  // Garde l'ordre des champs, contrairement à nlohmann::json.
using Secondes = std::chrono::duration<double>;

constexpr const char* consigne =
    "Extrais l'incident décrit par le message. Champs : service, gravite (basse, moyenne ou haute), hote et port. "
    "Mets null si le message ne donne pas l'information.";

// Ce que le programme connaît d'une réponse, quel que soit le fournisseur.
struct Reponse {
    std::string texte, fin = "inconnue";
    int entree = 0, sortie = 0;
    bool terminee = false;
};

struct Echec {
    std::string message;
    bool definitif = false;
    Secondes minimum{0};
};

static std::string variable(const char* nom, const char* defaut = "") {
    const char* valeur = std::getenv(nom);
    return valeur && *valeur ? valeur : defaut;
}

static int reglage(const char* nom, int defaut) {
    const std::string texte = variable(nom);
    int n = 0;
    const char* fin = texte.data() + texte.size();
    const auto [arret, erreur] = std::from_chars(texte.data(), fin, n);
    return erreur == std::errc{} && arret == fin && n >= 0 ? n : defaut;
}

// Le texte d'un champ, ou une chaîne vide s'il est absent, nul ou d'un autre type.
static std::string texte(const json& objet, const char* chemin) {
    const json valeur = objet.value(json::json_pointer(chemin), json());
    return valeur.is_string() ? valeur.get<std::string>() : "";
}

static int nombre(const json& objet, const char* chemin) {
    const json valeur = objet.value(json::json_pointer(chemin), json());
    return valeur.is_number_integer() ? valeur.get<int>() : 0;
}

// Cache les différences entre deux API derrière quatre opérations.
class Format {
public:
    virtual ~Format() = default;
    virtual std::string chemin() const = 0;
    virtual std::vector<std::string> entetes(const std::string& cle) const = 0;
    virtual json corps(const std::string& modele, int maximum, const std::string& question,
                       const std::optional<json>& schema) const = 0;
    // Met la réponse à jour et renvoie le nouveau morceau de texte. Lève une exception si le bloc est illisible.
    virtual std::string lire(const std::string& donnees, Reponse& r) const = 0;
};

class Openai : public Format {
public:
    std::string chemin() const override { return "/chat/completions"; }

    std::vector<std::string> entetes(const std::string& cle) const override {
        if (cle.empty()) return {};
        return {"Authorization: Bearer " + cle};
    }

    json corps(const std::string& modele, int maximum, const std::string& question,
               const std::optional<json>& schema) const override {
        json corps = {{"model", modele}, {"max_completion_tokens", maximum}, {"stream", true}};
        corps["stream_options"]["include_usage"] = true;
        json messages = json::array();
        if (schema) {
            messages.push_back({{"role", "system"}, {"content", consigne}});
            corps["response_format"]["type"] = "json_schema";
            corps["response_format"]["json_schema"] = {{"name", "sortie"}, {"strict", true}, {"schema", *schema}};
        }
        messages.push_back({{"role", "user"}, {"content", question}});
        corps["messages"] = std::move(messages);
        if (const auto effort = variable("LLM_REASONING_EFFORT"); !effort.empty()) corps["reasoning_effort"] = effort;
        return corps;
    }

    std::string lire(const std::string& donnees, Reponse& r) const override {
        if (donnees == "[DONE]") {
            r.terminee = true;
            return "";
        }
        const json bloc = json::parse(donnees);
        if (bloc.contains("error") && !bloc["error"].is_null()) throw std::runtime_error("erreur dans le flux");
        if (bloc.contains("usage") && bloc["usage"].is_object()) {
            r.entree = nombre(bloc, "/usage/prompt_tokens");
            r.sortie = nombre(bloc, "/usage/completion_tokens");
        }
        const auto raison = texte(bloc, "/choices/0/finish_reason");  // Vide dans le bloc de consommation.
        if (!raison.empty() && r.fin != "refus") {
            r.fin = raison == "stop" ? "complet" : raison == "length" ? "longueur"
                  : raison == "content_filter" ? "refus" : "inconnue";
        }
        if (!texte(bloc, "/choices/0/delta/refusal").empty()) r.fin = "refus";
        return texte(bloc, "/choices/0/delta/content");
    }
};

class Anthropic : public Format {
public:
    std::string chemin() const override { return "/messages"; }

    std::vector<std::string> entetes(const std::string& cle) const override {
        std::vector<std::string> lignes = {"anthropic-version: 2026-10-21"};
        if (!cle.empty()) lignes.push_back("x-api-key: " + cle);
        return lignes;
    }

    json corps(const std::string& modele, int maximum, const std::string& question,
               const std::optional<json>& schema) const override {
        json corps = {{"model", modele}, {"max_tokens", maximum}, {"stream", true}};
        corps["messages"] = json::array({json{{"role", "user"}, {"content", question}}});
        if (schema) {
            corps["system"] = consigne;
            corps["output_config"]["format"] = {{"type", "json_schema"}, {"schema", *schema}};
        }
        return corps;
    }

    std::string lire(const std::string& donnees, Reponse& r) const override {
        const json bloc = json::parse(donnees);
        const auto genre = texte(bloc, "/type");
        if (genre == "error") throw std::runtime_error("erreur dans le flux");
        if (genre == "message_start") {  // Les jetons relus dans le cache sont comptés à part.
            r.entree = nombre(bloc, "/message/usage/input_tokens") +
                       nombre(bloc, "/message/usage/cache_read_input_tokens") +
                       nombre(bloc, "/message/usage/cache_creation_input_tokens");
        } else if (genre == "content_block_delta") {
            return texte(bloc, "/delta/text");
        } else if (genre == "message_delta") {
            const auto raison = texte(bloc, "/delta/stop_reason");
            r.sortie = nombre(bloc, "/usage/output_tokens");
            r.fin = raison == "end_turn" || raison == "stop_sequence" ? "complet"
                  : raison == "max_tokens" ? "longueur" : raison == "refusal" ? "refus" : "inconnue";
        } else if (genre == "message_stop") {
            r.terminee = true;
        }
        return "";  // « ping » et les types inconnus sont ignorés.
    }
};

// Assemble les événements SSE à partir de paquets découpés n'importe où.
class LecteurSse {
public:
    explicit LecteurSse(std::function<void(const std::string&)> traiter) : traiter_(std::move(traiter)) {}

    void recevoir(std::string_view paquet) {
        for (const char octet : paquet) {
            if (octet != '\n') {
                ligne_ += octet;
                continue;
            }
            if (ligne_.ends_with('\r')) ligne_.pop_back();
            if (ligne_.starts_with("data:")) {
                if (donnees_) *donnees_ += '\n';
                donnees_ = donnees_.value_or("") + ligne_.substr(ligne_.starts_with("data: ") ? 6 : 5);
            } else if (ligne_.empty() && donnees_) {
                traiter_(*std::exchange(donnees_, std::nullopt));
            }
            ligne_.clear();
        }
    }

private:
    std::function<void(const std::string&)> traiter_;
    std::string ligne_;
    std::optional<std::string> donnees_;
};

// Un seul essai. Remplit « r » au fil du flux.
static std::expected<void, Echec> essayer(const Format& format, const std::string& corps, bool afficher, Reponse& r) {
    const std::unique_ptr<CURL, decltype(&curl_easy_cleanup)> client(curl_easy_init(), curl_easy_cleanup);
    std::unique_ptr<curl_slist, decltype(&curl_slist_free_all)> entetes(nullptr, curl_slist_free_all);
    auto lignes = format.entetes(variable("LLM_API_KEY"));
    lignes.push_back("Content-Type: application/json");
    for (const auto& ligne : lignes) entetes.reset(curl_slist_append(entetes.release(), ligne.c_str()));

    std::string anomalie;
    LecteurSse lecteur([&](const std::string& donnees) {
        if (r.terminee) return;
        const auto morceau = format.lire(donnees, r);
        r.texte += morceau;
        if (afficher && !morceau.empty()) {
            std::print("{}", morceau);
            std::fflush(stdout);
        }
    });
    // Une exception ne doit jamais traverser curl, écrit en C : elle est arrêtée ici.
    std::function<bool(std::string_view)> paquet = [&](std::string_view octets) {
        long code = 0;
        curl_easy_getinfo(client.get(), CURLINFO_RESPONSE_CODE, &code);
        if (code != 200) return true;
        try {
            lecteur.recevoir(octets);
        } catch (const std::exception&) {
            anomalie = "erreur ou bloc illisible dans le flux";
        }
        return anomalie.empty() && !r.terminee;
    };
    const auto rappel = +[](char* octets, size_t unite, size_t quantite, void* contexte) -> size_t {
        const size_t total = unite * quantite;
        return (*static_cast<decltype(paquet)*>(contexte))({octets, total}) ? total : 0;
    };
    const std::string adresse = variable("LLM_BASE_URL") + format.chemin();
    curl_easy_setopt(client.get(), CURLOPT_URL, adresse.c_str());
    curl_easy_setopt(client.get(), CURLOPT_HTTPHEADER, entetes.get());
    curl_easy_setopt(client.get(), CURLOPT_POSTFIELDS, corps.c_str());
    curl_easy_setopt(client.get(), CURLOPT_WRITEFUNCTION, rappel);
    curl_easy_setopt(client.get(), CURLOPT_WRITEDATA, &paquet);
    curl_easy_setopt(client.get(), CURLOPT_TIMEOUT, static_cast<long>(reglage("DELAI_S", 120)));
    const CURLcode retour = curl_easy_perform(client.get());

    if (r.terminee) return {};  // Nous avons arrêté curl nous-mêmes : son code d'erreur est sans objet.
    long code = 0;
    curl_off_t attente = 0;
    curl_header* entete = nullptr;
    curl_easy_getinfo(client.get(), CURLINFO_RESPONSE_CODE, &code);
    curl_easy_getinfo(client.get(), CURLINFO_RETRY_AFTER, &attente);
    if (code != 0 && code != 200) {
        const bool interdit =
            curl_easy_header(client.get(), "x-should-retry", 0, CURLH_HEADER, -1, &entete) == CURLHE_OK &&
            std::string_view(entete->value) == "false";
        return std::unexpected(Echec{"HTTP " + std::to_string(code), interdit || (code != 429 && code < 500),
                                     Secondes(static_cast<double>(attente))});
    }
    if (anomalie.empty()) anomalie = retour == CURLE_OK ? "flux interrompu" : curl_easy_strerror(retour);
    return std::unexpected(Echec{anomalie});
}

// Renvoie l'incident, ou la raison du refus. Le schéma du serveur ne suffit pas.
static std::expected<json, std::string> valider(const std::string& recu) {
    const json objet = json::parse(recu, nullptr, false);  // Sans exception : « discarded » si illisible.
    if (objet.is_discarded()) return std::unexpected("JSON illisible");
    if (!objet.is_object() || objet.size() != 4 || !objet.contains("service") || !objet.contains("gravite") ||
        !objet.contains("hote") || !objet.contains("port")) {
        return std::unexpected("les quatre champs attendus, et eux seuls, doivent être présents");
    }
    if (texte(objet, "/service").find_first_not_of(" \t\r\n") == std::string::npos) {
        return std::unexpected("service : texte non vide attendu");
    }
    if (!std::set<std::string>{"basse", "moyenne", "haute"}.contains(texte(objet, "/gravite"))) {
        return std::unexpected("gravite : valeur inconnue");
    }
    if (const auto& hote = objet["hote"]; !hote.is_null() && !hote.is_string()) {
        return std::unexpected("hote : texte ou null attendu");
    }
    const auto& port = objet["port"];
    if (!port.is_null() && !(port.is_number_integer() && port >= 1 && port <= 65535)) {
        return std::unexpected("port : entier de 1 à 65535 ou null attendu");
    }
    return objet;
}

static int signaler(int code, const std::string& message) {
    std::println(stderr, "{}", message);
    return code;
}

int main(int argc, char** argv) {
    const std::vector<std::string> arguments(argv + 1, argv + argc);
    const bool extraire = arguments.size() == 2 && arguments[0] == "extraire";
    const bool discuter = arguments.size() == 1 && arguments[0] == "discuter";
    const auto api = variable("LLM_API", "openai");
    std::unique_ptr<Format> format;
    if (api == "openai") format = std::make_unique<Openai>();
    if (api == "anthropic") format = std::make_unique<Anthropic>();
    if (!(extraire || discuter) || !format || variable("LLM_BASE_URL").empty()) {
        return signaler(2, "erreur : usage : LLM_BASE_URL=… client discuter | extraire schema.json");
    }
    std::optional<json> schema;
    if (extraire) {
        std::ifstream fichier(arguments[1]);
        schema = json::parse(fichier, nullptr, false);
        if (schema->is_discarded()) return signaler(2, "erreur : schéma illisible");
    }
    std::string question{std::istreambuf_iterator<char>(std::cin), {}};
    question.erase(question.find_last_not_of(" \t\r\n") + 1);
    const std::string corps =
        format->corps(variable("LLM_MODEL", "faux-llm-1"), reglage("LLM_MAX_JETONS", 4096), question, schema).dump();

    std::mt19937 hasard(std::random_device{}());
    const int essais = reglage("ESSAIS", 3);
    Reponse r;
    for (int essai = 1;; essai++) {
        r = {};
        const auto issue = essayer(*format, corps, discuter, r);
        if (issue) break;
        const Echec& echec = issue.error();
        if (discuter && !r.texte.empty()) {  // Un texte déjà lu par quelqu'un ne se rejoue pas.
            return signaler(3, "\nerreur : réponse interrompue, " + echec.message);
        }
        if (echec.definitif || essai >= essais) return signaler(1, "erreur : " + echec.message);
        const Secondes pleine(reglage("ATTENTE_MS", 500) / 1000.0 * std::pow(2, essai - 1));
        std::this_thread::sleep_for(
            std::max(echec.minimum, pleine * std::uniform_real_distribution(0.5, 1.0)(hasard)));
    }
    std::println(stderr, "fin={} entree={} sortie={}", r.fin, r.entree, r.sortie);
    if (discuter) {
        std::println("");
        return r.fin == "refus" ? 4 : 0;
    }
    if (r.fin != "complet") return signaler(4, "erreur : réponse incomplète ou refusée");
    const auto incident = valider(r.texte);
    if (!incident) return signaler(4, "erreur : sortie invalide, " + incident.error());
    std::println("{}", incident->dump());
    return 0;
}
