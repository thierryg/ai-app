// Une équipe d'agents en A2A 1.0. « agent PORT » : un spécialiste qui lit des journaux. « superviseur » : il répartit et rassemble.
#include "http.hpp"

#include <array>
#include <atomic>
#include <chrono>
#include <condition_variable>
#include <curl/curl.h>
#include <expected>
#include <filesystem>
#include <fstream>
#include <future>
#include <iostream>
#include <list>
#include <memory>
#include <mutex>
#include <nlohmann/json.hpp>
#include <openssl/evp.h>
#include <random>
#include <ranges>
#include <semaphore>
#include <set>
#include <sstream>
#include <stop_token>
#include <vector>

using json = nlohmann::ordered_json;
using Horloge = std::chrono::steady_clock;
using namespace std::chrono_literals;
namespace fs = std::filesystem;

constexpr std::string_view VERSION = "1.0";
constexpr std::size_t RELAIS_MAX = 3, GARDEES = 500, OCTETS_MAX = 1 << 20;

/// Une raison à montrer. Toute autre exception est une panne : on n'en dit pas plus à l'extérieur.
struct Refus : std::runtime_error { using runtime_error::runtime_error; };

std::string reglage(const char* nom, std::string defaut = "") {
    const char* valeur = std::getenv(nom);
    return valeur ? valeur : std::move(defaut);
}

const json& consignes() {
    static const json LUES = [] { std::ifstream f(reglage("CONSIGNES")); return json::parse(f); }();
    return LUES;
}

std::string identifiant() {
    std::random_device hasard;
    std::array<unsigned, 4> m{hasard(), hasard(), hasard(), hasard()};
    return std::format("{:08x}-{:04x}-4{:03x}-{:04x}-{:04x}{:08x}", m[0], m[1] >> 16, m[1] & 0xfff, 0x8000 | (m[2] >> 16 & 0x3fff), m[2] & 0xffff, m[3]);
}

/// Un appel HTTP, que « arret » peut couper depuis un autre fil. Lève une exception si l'on n'obtient pas de JSON.
std::pair<long, json> envoyer(const std::string& url, const json* corps, const std::vector<std::string>& entetes = {}, std::chrono::seconds delai = 60s, std::stop_token arret = {}) {
    const std::unique_ptr<CURL, decltype(&curl_easy_cleanup)> c(curl_easy_init(), curl_easy_cleanup);
    curl_slist* brut = curl_slist_append(nullptr, "Content-Type: application/json");
    for (const auto& e : entetes) brut = curl_slist_append(brut, e.c_str());
    const std::unique_ptr<curl_slist, decltype(&curl_slist_free_all)> liste(brut, curl_slist_free_all);
    std::string recu;
    const std::string envoi = corps ? corps->dump() : "";
    curl_easy_setopt(c.get(), CURLOPT_URL, url.c_str());
    curl_easy_setopt(c.get(), CURLOPT_HTTPHEADER, liste.get());
    curl_easy_setopt(c.get(), CURLOPT_NOSIGNAL, 1L);
    curl_easy_setopt(c.get(), CURLOPT_TIMEOUT, static_cast<long>(delai.count()));
    if (corps) curl_easy_setopt(c.get(), CURLOPT_POSTFIELDS, envoi.c_str());
    curl_easy_setopt(c.get(), CURLOPT_WRITEDATA, &recu);
    curl_easy_setopt(c.get(), CURLOPT_WRITEFUNCTION, +[](char* octets, std::size_t un, std::size_t n, void* contexte) noexcept -> std::size_t {
        auto& tout = *static_cast<std::string*>(contexte);
        if (tout.size() + un * n > OCTETS_MAX) return 0;
        tout.append(octets, un * n);
        return un * n;
    });
    curl_easy_setopt(c.get(), CURLOPT_NOPROGRESS, 0L);           // curl appelle cette fonction au moins une fois par seconde, même dans le silence.
    curl_easy_setopt(c.get(), CURLOPT_XFERINFODATA, &arret);
    curl_easy_setopt(c.get(), CURLOPT_XFERINFOFUNCTION, +[](void* contexte, curl_off_t, curl_off_t, curl_off_t, curl_off_t) noexcept -> int {
        return static_cast<const std::stop_token*>(contexte)->stop_requested();
    });
    if (const auto erreur = curl_easy_perform(c.get()); erreur != CURLE_OK) throw std::runtime_error(curl_easy_strerror(erreur));
    long code = 0;
    curl_easy_getinfo(c.get(), CURLINFO_RESPONSE_CODE, &code);
    return {code, json::parse(recu)};
}

/// Rend (réponse, jetons). Avec un schéma, la réponse est déjà lue comme du JSON.
std::pair<json, long long> modele(const std::string& consigne, const std::string& texte, const json* schema = nullptr, std::stop_token arret = {}) {
    json corps{{"model", reglage("LLM_MODEL", "faux-llm-1")}, {"temperature", 0}, {"max_tokens", 600},
               {"messages", json::array({{{"role", "system"}, {"content", consigne}}, {{"role", "user"}, {"content", texte}}})}};
    if (schema) corps["response_format"] = {{"type", "json_schema"}, {"json_schema", {{"name", "reponse"}, {"strict", true}, {"schema", *schema}}}};
    const auto cle = reglage("LLM_API_KEY");
    const auto [code, r] = envoyer(reglage("LLM_BASE_URL") + "/chat/completions", &corps, cle.empty() ? std::vector<std::string>{} : std::vector{"Authorization: Bearer " + cle}, 300s, arret);
    if (code != 200 || r.at("choices").at(0).at("finish_reason") != "stop") throw Refus("réponse du modèle inutilisable");
    const auto contenu = r["choices"][0].at("message").at("content").get<std::string>();
    return {schema ? json::parse(contenu) : json(contenu), r.at("usage").at("total_tokens").get<long long>()};
}

std::string joindre(const auto& morceaux, std::string_view entre) {
    std::string tout;
    for (const auto& m : morceaux) tout += (tout.empty() ? "" : std::string(entre)) + m;
    return tout;
}

/// Un champ facultatif d'un objet JSON, sans jamais lever d'exception.
json champ(const json& objet, const char* nom) { return objet.is_object() && objet.contains(nom) ? objet[nom] : json(); }
std::string chaine(const json& objet, const char* nom) { const auto c = champ(objet, nom); return c.is_string() ? c.get<std::string>() : ""; }

// ---------------- Le spécialiste ----------------

struct Erreur { json objet; };                                   // Une erreur JSON-RPC, prête à partir.

Erreur erreur(int code, std::string_view message) { return {{{"code", code}, {"message", message}}}; }
Erreur raison(int code, std::string_view message, std::string_view raison) {
    return {{{"code", code}, {"message", message}, {"data", json::array({{{"@type", "type.googleapis.com/google.rpc.ErrorInfo"}, {"reason", raison}, {"domain", "a2a-protocol.org"}}})}}};
}
Erreur invalide(std::string_view champ, std::string_view message) {
    const json violation{{"field", champ}, {"description", message}};
    return {{{"code", -32602}, {"message", message}, {"data", json::array({{{"@type", "type.googleapis.com/google.rpc.BadRequest"}, {"fieldViolations", json::array({violation})}}})}}};
}

enum class Etat { soumise, en_cours, question, finie, ratee, annulee, refusee };
constexpr std::array<std::string_view, 7> NOMS{"TASK_STATE_SUBMITTED", "TASK_STATE_WORKING", "TASK_STATE_INPUT_REQUIRED", "TASK_STATE_COMPLETED", "TASK_STATE_FAILED", "TASK_STATE_CANCELED", "TASK_STATE_REJECTED"};

struct Tache {
    const std::string id = identifiant(), qui, contexte;
    Etat etat = Etat::soumise;
    std::string texte, date;
    long long numero = 0;
    json artefact;
    std::stop_source arret;                                      // Le demander coupe l'appel au modèle.

    Tache(std::string q, std::string c) : qui(std::move(q)), contexte(std::move(c)) {}

    void passer(Etat nouveau, std::string pourquoi = "") {
        const auto t = std::chrono::system_clock::now();
        etat = nouveau;
        texte = std::move(pourquoi);
        numero = std::chrono::duration_cast<std::chrono::nanoseconds>(t.time_since_epoch()).count();
        date = std::format("{:%FT%T}Z", std::chrono::floor<std::chrono::milliseconds>(t));
    }
    bool terminale() const { return etat >= Etat::finie; }
    json vue(bool artefacts = true) const {
        json v{{"id", id}, {"contextId", contexte}, {"status", {{"state", NOMS[std::to_underlying(etat)]}, {"timestamp", date}}}};
        if (!texte.empty())
            v["status"]["message"] = {{"messageId", identifiant()}, {"role", "ROLE_AGENT"}, {"taskId", id}, {"contextId", contexte}, {"parts", json::array({{{"text", texte}}})}};
        if (artefacts && !artefact.is_null()) v["artifacts"] = json::array({artefact});
        return v;
    }
};

std::map<std::string, fs::path> journaux() {
    std::map<std::string, fs::path> trouves;
    for (const auto& f : fs::directory_iterator(reglage("JOURNAUX", ".")))
        if (f.is_regular_file() && !f.is_symlink() && f.path().extension() == ".log") trouves[f.path().stem()] = f.path();
    return trouves;
}

std::pair<json, long long> enqueter(const std::string& service, std::stop_token arret) {
    std::ifstream fichier(journaux().at(service));
    std::vector<std::string> lignes;
    std::string numerotees, remarque;
    for (std::string ligne; std::getline(fichier, ligne);) {
        lignes.push_back(ligne);
        numerotees += std::format("{}| {}\n", lignes.size(), ligne);
    }
    long long total = 0;
    for (int essai = 0; essai < 2; ++essai) {
        const auto [r, jetons] = modele(consignes().at("lecteur"), std::format("### {}\n{}\nQuelle est la cause ?{}", service, numerotees, remarque), &consignes().at("schema_rapport"), arret);
        total += jetons;
        const auto cause = r.at("cause").get<std::string>();
        if (cause == "aucune") return {{{"service", service}, {"cause", cause}, {"heure", nullptr}, {"preuve", nullptr}}, total};
        if (const auto n = r.at("ligne").get<long long>(); n >= 1 && n <= std::ssize(lignes)) {    // Le modèle montre une ligne, le programme la recopie : rien ne s'invente.
            const auto& preuve = lignes[static_cast<std::size_t>(n - 1)];
            return {{{"service", service}, {"cause", cause}, {"heure", preuve.substr(0, preuve.find(' '))}, {"preuve", preuve}}, total};
        }
        remarque = std::format(" Le numéro de ligne va de 1 à {}.", lignes.size());
    }
    throw Refus("aucune preuve : la ligne citée n'existe pas");
}

class Specialiste {
    const std::string nom = reglage("NOM", "superviseur"), url;
    const json jetons = json::parse(reglage("JETONS", "{}"));
    std::mutex verrou;                                           // Protège les tâches et les messages.
    std::condition_variable change;
    std::list<std::shared_ptr<Tache>> taches;                    // Partagées : une tâche oubliée vit encore tant qu'un fil la regarde.
    std::map<std::pair<std::string, std::string>, std::shared_ptr<Tache>> messages;
    std::counting_semaphore<> places{std::stoi(reglage("PLACES", "2"))};

    // ---- Le travail ----

    void travailler(const std::shared_ptr<Tache>& tache, const std::string& service) {
        places.acquire();
        {
            const std::scoped_lock garde(verrou);
            if (tache->etat != Etat::soumise) return places.release();
            tache->passer(Etat::en_cours);
            change.notify_all();
        }
        json artefact;                                           // Le verrou n'est jamais gardé pendant l'appel au modèle.
        std::string echec;
        try {
            const auto [rapport, total] = enqueter(service, tache->arret.get_token());
            artefact = {{"artifactId", "rapport"}, {"name", "rapport"}, {"parts", json::array({{{"data", rapport}, {"mediaType", "application/json"}}})}, {"metadata", {{"jetons", total}}}};
        } catch (const Refus& e) {
            echec = e.what();
        } catch (const std::exception&) {
            echec = "le modèle ne répond pas";
        }
        places.release();
        const std::scoped_lock garde(verrou);
        if (tache->etat != Etat::en_cours) return;               // Annulée pendant le travail : le résultat arrive trop tard, on le jette.
        tache->artefact = artefact;
        tache->passer(echec.empty() ? Etat::finie : Etat::ratee, echec);
        change.notify_all();
    }

    // ---- Le protocole ----

    std::shared_ptr<Tache> mienne(const json& id, const std::string& qui) const {
        const auto t = std::ranges::find_if(taches, [&](const auto& t) { return id == t->id && t->qui == qui; });
        if (t == taches.end()) throw raison(-32001, "tâche inconnue", "TASK_NOT_FOUND");    // « Pas à vous » et « n'existe pas » : la même réponse.
        return *t;
    }

    json envoyer(const json& params, const std::string& qui) {
        const auto m = champ(params, "message"), parts = champ(m, "parts"), suite = champ(params, "configuration");
        const auto numero = chaine(m, "messageId");
        if (numero.empty()) throw invalide("message.messageId", "message.messageId est obligatoire");
        if (chaine(m, "role") != "ROLE_USER") throw invalide("message.role", "message.role doit valoir ROLE_USER");
        if (!parts.is_array() || parts.empty() || !std::ranges::all_of(parts, [](const json& p) { return p.is_object() && !p.empty(); }))
            throw invalide("message.parts", "message.parts doit contenir au moins une partie");
        if (std::ranges::any_of(parts, [](const json& p) { return p.contains("raw") || p.contains("url"); }))
            throw raison(-32005, "cet agent lit du texte et du JSON, pas des fichiers", "CONTENT_TYPE_NOT_SUPPORTED");
        std::unique_lock garde(verrou);
        auto tache = messages[{qui, numero}];                    // Le même message, renvoyé après une coupure : la même tâche.
        if (!tache) {
            try {
                tache = accueillir(m, parts, qui);
            } catch (...) {
                messages.erase({qui, numero});
                throw;
            }
            messages[{qui, numero}] = tache;
            oublier();
        }
        if (champ(suite, "returnImmediately") != true) change.wait(garde, [&] { return tache->terminale() || tache->etat == Etat::question; });
        return {{"task", tache->vue()}};
    }

    std::shared_ptr<Tache> accueillir(const json& m, const json& parts, const std::string& qui) {
        const auto contexte = chaine(m, "contextId");
        std::shared_ptr<Tache> tache;
        if (!chaine(m, "taskId").empty()) {
            tache = mienne(m["taskId"], qui);
            if (!contexte.empty() && contexte != tache->contexte) throw invalide("message.contextId", "contextId ne correspond pas à cette tâche");
            if (tache->etat != Etat::question) throw raison(-32004, "cette tâche n'attend pas de message", "UNSUPPORTED_OPERATION");
        } else {
            tache = taches.emplace_back(std::make_shared<Tache>(qui, contexte.empty() ? identifiant() : contexte));
        }
        std::vector<std::string> trajet;
        for (const auto& etape : champ(champ(m, "metadata"), "trajet")) trajet.push_back(etape.is_string() ? etape.get<std::string>() : etape.dump());
        const auto connus = journaux();
        const auto liste = joindre(connus | std::views::keys, ", ");
        const auto service = choisir(parts, connus);
        if (std::ranges::contains(trajet, nom) || trajet.size() > RELAIS_MAX)    // Je l'ai déjà eue en main : la reprendre serait tourner en rond.
            tache->passer(Etat::refusee, "boucle de délégation : " + joindre(trajet, " → "));
        else if (!service)
            tache->passer(Etat::question, "Quel service ? Je connais : " + liste);
        else if (!connus.contains(*service))
            tache->passer(Etat::refusee, "service inconnu. Je connais : " + liste);
        else {
            tache->passer(Etat::soumise);
            std::thread([this, tache, s = *service] { travailler(tache, s); }).detach();
        }
        change.notify_all();
        return tache;
    }

    static std::optional<std::string> choisir(const json& parts, const std::map<std::string, fs::path>& connus) {
        std::string texte;
        for (const auto& p : parts) {
            if (const auto donnee = champ(p, "data"); donnee.is_object() && donnee.contains("service")) return chaine(donnee, "service");
            texte += chaine(p, "text") + " ";
        }
        std::ranges::transform(texte, texte.begin(), [](unsigned char c) { return std::strchr(".?,", c) ? ' ' : static_cast<char>(std::tolower(c)); });
        std::set<std::string> nommes;
        std::istringstream mots(texte);
        for (std::string mot; mots >> mot;)
            if (connus.contains(mot)) nommes.insert(mot);
        return nommes.size() == 1 ? std::optional(*nommes.begin()) : std::nullopt;
    }

    void oublier() {
        while (taches.size() > GARDEES) {
            const auto vieille = std::ranges::find_if(taches, &Tache::terminale, [](const auto& t) -> const Tache& { return *t; });
            if (vieille == taches.end()) return;
            std::erase_if(messages, [&](const auto& m) { return m.second == *vieille; });
            taches.erase(vieille);
        }
    }

    json annuler(const json& params, const std::string& qui) {
        const std::scoped_lock garde(verrou);
        const auto tache = mienne(champ(params, "id"), qui);
        if (tache->terminale()) throw raison(-32002, "cette tâche est terminée", "TASK_NOT_CANCELABLE");
        tache->passer(Etat::annulee);
        tache->arret.request_stop();                             // Couper l'appel au modèle : sinon il calcule, et se paie, pour rien.
        change.notify_all();
        return tache->vue();
    }

    json lister(const json& params, const std::string& qui) {
        const auto taille = params.value("pageSize", json(50)), jeton = champ(params, "pageToken");
        if (!taille.is_number_integer() || taille < 1 || taille > 100) throw invalide("pageSize", "pageSize va de 1 à 100");
        const auto suite = jeton.is_string() ? jeton.get<std::string>() : "";
        if (suite.size() > 18 + 1 || !std::ranges::all_of(suite, [](unsigned char c) { return std::isdigit(c); })) throw invalide("pageToken", "pageToken inconnu");
        const auto contexte = chaine(params, "contextId"), voulu = chaine(params, "status");
        const std::scoped_lock garde(verrou);
        std::vector<std::shared_ptr<Tache>> choix;
        for (const auto& t : taches)
            if (t->qui == qui && (contexte.empty() || contexte == t->contexte) && (voulu.empty() || voulu == "TASK_STATE_UNSPECIFIED" || voulu == NOMS[std::to_underlying(t->etat)])) choix.push_back(t);
        std::ranges::sort(choix, std::greater{}, &Tache::numero);
        const auto total = choix.size();
        if (!suite.empty()) std::erase_if(choix, [n = std::stoll(suite)](const auto& t) { return t->numero >= n; });
        json page = json::array();
        for (const auto& t : choix | std::views::take(taille.get<int>())) page.push_back(t->vue(champ(params, "includeArtifacts") == true));
        const auto n = page.size();
        return {{"tasks", page}, {"totalSize", total}, {"pageSize", n}, {"nextPageToken", choix.size() > n ? std::to_string(choix[n - 1]->numero) : ""}};
    }

    json faire(const json& demande, const std::string& version, const std::string& qui) {
        const auto params = demande.value("params", json::object());
        if (!params.is_object()) throw erreur(-32602, "params doit être un objet");
        if (version != VERSION)                                  // Sans en-tête, la norme impose de lire « 0.3 ».
            throw raison(-32009, std::format("version {} non prise en charge ; cet agent parle : {}", version.empty() ? "0.3" : version, VERSION), "VERSION_NOT_SUPPORTED");
        const auto methode = demande["method"].get<std::string>();
        if (methode == "SendMessage") return envoyer(params, qui);
        if (methode == "CancelTask") return annuler(params, qui);
        if (methode == "ListTasks") return lister(params, qui);
        if (methode == "GetTask") {
            const std::scoped_lock garde(verrou);
            return mienne(champ(params, "id"), qui)->vue();
        }
        if (methode == "SendStreamingMessage" || methode == "SubscribeToTask" || methode == "GetExtendedAgentCard")
            throw raison(-32004, "la carte de cet agent n'annonce pas cette capacité", "UNSUPPORTED_OPERATION");
        if (methode.ends_with("TaskPushNotificationConfig") || methode.ends_with("TaskPushNotificationConfigs"))
            throw raison(-32003, "cet agent n'envoie pas de notification", "PUSH_NOTIFICATION_NOT_SUPPORTED");
        throw erreur(-32601, "méthode inconnue");
    }

    json carte() const {
        const auto connus = journaux();
        json etiquettes = json::array(), exemples = json::array();
        for (const auto& s : connus | std::views::keys) etiquettes.push_back("service:" + s);
        if (!connus.empty()) exemples.push_back(json{{"service", connus.begin()->first}}.dump());
        return {{"name", nom}, {"description", std::format("Lit les journaux de : {}. Rend la cause d'une panne, avec sa preuve. Ne répare rien.", joindre(connus | std::views::keys, ", "))}, {"version", "1.0.0"},
                {"supportedInterfaces", json::array({{{"url", url}, {"protocolBinding", "JSONRPC"}, {"protocolVersion", VERSION}}})},
                {"capabilities", {{"streaming", false}, {"pushNotifications", false}}}, {"defaultInputModes", {"application/json", "text/plain"}}, {"defaultOutputModes", json::array({"application/json"})},
                {"securitySchemes", {{"jeton", {{"httpAuthSecurityScheme", {{"scheme", "Bearer"}}}}}}}, {"securityRequirements", json::array({{{"schemes", {{"jeton", {{"list", json::array()}}}}}}})},
                {"skills", json::array({{{"id", "enqueter"}, {"name", "Enquêter sur un service"}, {"description", "Cherche la cause d'une panne dans un journal."}, {"tags", etiquettes}, {"examples", exemples}}})}};
    }

    json traiter(const std::string& corps, const std::string& version, const std::string& qui) {
        const auto demande = json::parse(corps, nullptr, false);
        json r{{"jsonrpc", "2.0"}, {"id", nullptr}};
        if (demande.is_discarded()) {
            r["error"] = erreur(-32700, "JSON illisible").objet;
            return r;
        }
        const auto id = champ(demande, "id");
        if (chaine(demande, "jsonrpc") != "2.0" || !champ(demande, "method").is_string() || !(id.is_string() || id.is_number_integer())) {
            r["error"] = erreur(-32600, "demande JSON-RPC attendue").objet;
            return r;
        }
        r["id"] = id;
        try {
            r["result"] = faire(demande, version, qui);
        } catch (const Erreur& e) {
            r["error"] = e.objet;
        }
        return r;
    }

public:
    explicit Specialiste(int port) : url(reglage("URL_PUBLIQUE", std::format("http://127.0.0.1:{}/a2a", port))) {}

    void repondre(const http::Requete& r) {
        if (r.methode == "GET" && r.chemin == "/.well-known/agent-card.json") {    // Publique : elle dit comment s'identifier, pas les secrets.
            const auto texte = carte().dump();
            std::array<unsigned char, EVP_MAX_MD_SIZE> resume;
            EVP_Digest(texte.data(), texte.size(), resume.data(), nullptr, EVP_sha256(), nullptr);
            std::string marque = "\"";
            for (int i = 0; i < 8; ++i) marque += std::format("{:02x}", resume[i]);
            marque += '"';
            if (r.entete("if-none-match") == marque) r.repondre(304, "");    // Le client a déjà cette version.
            else r.repondre(200, texte, {{"Cache-Control", "max-age=60"}, {"ETag", marque}});
            return;
        }
        if (r.methode != "POST" || r.chemin != "/a2a") return void(r.repondre(404, R"({"erreur": "chemin inconnu"})"));
        auto autorisation = r.entete("authorization");
        std::ranges::transform(autorisation.begin(), autorisation.begin() + std::min<std::ptrdiff_t>(7, std::ssize(autorisation)), autorisation.begin(), [](unsigned char c) { return static_cast<char>(std::tolower(c)); });
        const auto qui = autorisation.starts_with("bearer ") ? chaine(jetons, autorisation.substr(7).c_str()) : "";
        if (qui.empty()) return void(r.repondre(401, R"({"erreur": "jeton attendu"})", {{"WWW-Authenticate", "Bearer"}}));
        if (!r.corps) return void(r.repondre(413, R"({"erreur": "corps absent ou trop long"})"));
        r.repondre(200, traiter(*r.corps, r.entete("a2a-version"), qui).dump());
    }
};

// ---------------- Le superviseur ----------------

struct Agent { std::string nom, url; std::vector<std::string> services; };

/// « http://machine:port » : ce qui désigne une machine dans une adresse.
std::string origine(const std::string& url) {
    const auto debut = url.find("://");
    return debut == std::string::npos ? url : url.substr(0, url.find_first_of("/?#", debut + 3));
}

/// Une carte est un texte écrit par un autre : on la contrôle.
Agent decouvrir(const std::string& base) {
    const auto [code, c] = envoyer(base + "/.well-known/agent-card.json", nullptr, {}, 5s);
    Agent a;
    if (code == 200)
        for (const auto& i : champ(c, "supportedInterfaces"))
            if (a.url.empty() && chaine(i, "protocolBinding") == "JSONRPC" && chaine(i, "protocolVersion") == VERSION) a.url = i.at("url");
    if (a.url.empty()) throw Refus("aucune interface JSON-RPC 1.0");
    if (origine(a.url) != origine(base)) throw Refus("la carte désigne une autre machine");    // Sinon, notre jeton partirait chez un inconnu.
    a.nom = c.at("name");
    for (const auto& s : c.at("skills"))
        for (const auto& t : s.at("tags"))
            if (const auto e = t.get<std::string>(); e.starts_with("service:")) a.services.push_back(e.substr(8));
    return a;
}

class Superviseur {
    const json demande;
    const Horloge::time_point fin;
    std::atomic<long long> jetons = 0;
    std::mutex verrou;                                           // Protège le suivi.
    json suivi = json::array();

    using Resultat = std::expected<json, std::string>;           // Le rapport, ou la raison de son absence.

    static json appeler(const std::string& url, const char* methode, const json& params) {
        const json corps{{"jsonrpc", "2.0"}, {"id", 1}, {"method", methode}, {"params", params}};
        auto [code, r] = envoyer(url, &corps, {"Authorization: Bearer " + reglage("JETON"), std::format("A2A-Version: {}", VERSION)}, 10s);
        if (code != 200 || champ(r, "result").is_null()) {
            const auto message = chaine(champ(r, "error"), "message");
            throw Refus(message.empty() ? std::format("statut {}", code) : message);
        }
        return r["result"];
    }

    json deleguer(const Agent& agent, const std::string& service) {
        const json message{{"messageId", identifiant()}, {"role", "ROLE_USER"}, {"parts", json::array({{{"data", {{"service", service}}}, {"mediaType", "application/json"}}})},
                           {"metadata", {{"trajet", json::array({reglage("NOM", "superviseur")})}}}};
        const json params{{"message", message}, {"configuration", {{"returnImmediately", true}}}};
        json tache;
        try {
            tache = appeler(agent.url, "SendMessage", params).at("task");
        } catch (const Refus&) {
            throw;
        } catch (const std::exception&) {                        // Même messageId au second essai : la tâche n'existera pas deux fois.
            tache = appeler(agent.url, "SendMessage", params).at("task");
        }
        static const std::set<std::string> ARRETS{"TASK_STATE_COMPLETED", "TASK_STATE_FAILED", "TASK_STATE_CANCELED", "TASK_STATE_REJECTED", "TASK_STATE_INPUT_REQUIRED", "TASK_STATE_AUTH_REQUIRED"};
        for (auto attente = 50ms; !ARRETS.contains(tache.at("status").at("state")); attente = std::min(attente * 3 / 2, 1000ms)) {
            const json id{{"id", tache.at("id")}};
            if (Horloge::now() >= fin) {
                appeler(agent.url, "CancelTask", id);
                throw Refus("délai dépassé, tâche annulée");
            }
            std::this_thread::sleep_for(attente);
            tache = appeler(agent.url, "GetTask", id);
        }
        const auto etat = tache["status"]["state"].get<std::string>();
        if (etat != "TASK_STATE_COMPLETED") {
            const auto parts = champ(champ(tache["status"], "message"), "parts");
            const auto texte = parts.is_array() && !parts.empty() ? chaine(parts[0], "text") : "";
            throw Refus(texte.empty() ? etat : texte);
        }
        const auto rapport = tache.at("artifacts").at(0);
        if (const auto n = champ(champ(rapport, "metadata"), "jetons"); n.is_number_integer()) jetons += n.get<long long>();
        return rapport.at("parts").at(0).at("data");
    }

    /// Essaie chaque agent capable, l'un après l'autre.
    Resultat confier(const std::string& service, const std::vector<Agent>& agents) {
        Resultat resultat = std::unexpected("aucun agent ne connaît ce service");
        for (const auto& agent : agents) {
            if (!std::ranges::contains(agent.services, service)) continue;
            const auto debut = Horloge::now();
            try {
                resultat = deleguer(agent, service);
                if (chaine(*resultat, "service") != service) resultat = std::unexpected("rapport d'un autre service");
            } catch (const Refus& e) {
                resultat = std::unexpected(e.what());
            } catch (const std::exception&) {
                resultat = std::unexpected("agent injoignable");
            }
            const auto ms = std::chrono::round<std::chrono::milliseconds>(Horloge::now() - debut).count();
            noter({{"service", service}, {"agent", agent.nom}, {"resultat", resultat ? "rapport reçu" : resultat.error()}, {"ms", ms}});
            if (resultat || Horloge::now() >= fin) break;
        }
        return resultat;
    }

    void noter(json fait) {
        const std::scoped_lock garde(verrou);
        suivi.push_back(std::move(fait));
    }

    std::vector<std::string> planifier(const std::set<std::string>& connus) {
        const std::vector<std::string> tous(connus.begin(), connus.end());
        if (tous.empty()) return tous;
        const json schema{{"type", "object"}, {"additionalProperties", false}, {"required", json::array({"services"})},
                          {"properties", {{"services", {{"type", "array"}, {"items", {{"type", "string"}, {"enum", tous}}}}}}}};
        std::vector<std::string> choisis;
        try {
            const auto [plan, cout] = modele(consignes().at("plan"), std::format("Services : {}\nDemande : {}", joindre(tous, ", "), chaine(demande, "demande")), &schema);
            jetons += cout;
            std::ranges::copy_if(tous, std::back_inserter(choisis), [&](const auto& s) { return std::ranges::contains(plan.at("services"), json(s)); });
        } catch (const std::exception&) {
            choisis.clear();
        }
        return choisis.empty() ? tous : choisis;                 // Un plan vide ou perdu : on examine tout.
    }

    std::string rediger(const std::map<std::string, json>& rapports, const std::map<std::string, json>& manquants, const json& premiere) {
        const auto sans = manquants.empty() ? "" : std::format("Sans rapport : {}.", joindre(manquants | std::views::keys, ", "));
        if (rapports.empty()) return sans;                       // Rien à résumer : un modèle inventerait.
        std::vector<std::string> faits;
        for (const auto& [s, r] : rapports) faits.push_back(s + " : " + chaine(r, "cause") + (chaine(r, "heure").empty() ? "" : " depuis " + chaine(r, "heure")));
        std::string texte;
        try {
            const auto question = std::format("Demande : {}\nRapports :\n{}\nPremière panne : {}\n{}", demande.value("demande", "bilan de la nuit"), joindre(faits, "\n"), premiere.is_null() ? "aucune" : premiere.get<std::string>(), sans);
            const auto [redige, cout] = modele(consignes().at("synthese"), question);
            jetons += cout;
            texte = redige;
        } catch (const std::exception&) {
            texte = joindre(faits, " ; ");                       // Sans modèle, les faits suffisent.
        }
        texte.erase(texte.find_last_not_of(" \n\t") + 1);
        texte.erase(0, texte.find_first_not_of(" \n\t"));
        return sans.empty() ? texte : texte.empty() ? sans : texte + " " + sans;    // Le manque est écrit par le programme : le modèle pourrait l'oublier.
    }

public:
    explicit Superviseur(json d) : demande(std::move(d)), fin(Horloge::now() + std::chrono::milliseconds(static_cast<long long>(demande.value("delai", 60.0) * 1000))) {}

    json conduire() {
        std::vector<std::future<std::optional<Agent>>> cartes;   // std::async rend un « futur » : une valeur qui arrivera.
        const auto bases = json::parse(reglage("AGENTS", "[]"));
        for (const auto& base : bases)
            cartes.push_back(std::async(std::launch::async, [this, b = base.get<std::string>()] -> std::optional<Agent> {
                try {
                    return decouvrir(b);
                } catch (const Refus& e) {
                    noter({{"agent", b}, {"resultat", e.what()}});
                } catch (const std::exception&) {
                    noter({{"agent", b}, {"resultat", "agent injoignable"}});
                }
                return std::nullopt;
            }));
        std::vector<Agent> agents;
        std::set<std::string> connus;
        for (auto& carte : cartes)
            if (const auto a = carte.get()) {
                agents.push_back(*a);
                connus.insert(a->services.begin(), a->services.end());
            }
        const auto voulus = champ(demande, "services");
        const auto services = voulus.is_array() && !voulus.empty() ? voulus.get<std::vector<std::string>>() : planifier(connus);
        std::vector<std::future<Resultat>> travaux;
        for (const auto& s : services) travaux.push_back(std::async(std::launch::async, [&] { return confier(s, agents); }));
        std::map<std::string, json> rapports, manquants;
        json premiere;
        std::string plus_tot;
        for (std::size_t i = 0; i < services.size(); ++i) {
            const auto r = travaux[i].get();
            (r ? rapports : manquants)[services[i]] = r ? *r : json(r.error());
            if (!r || chaine(*r, "cause") == "aucune" || chaine(*r, "cause") == "dependance") continue;
            if (const auto heure = chaine(*r, "heure"); premiere.is_null() || heure < plus_tot) {    // Comparer des heures n'est pas un travail de modèle.
                premiere = services[i];
                plus_tot = heure;
            }
        }
        const auto etat = rapports.empty() ? "echec" : manquants.empty() ? "complet" : "partiel";
        const auto reponse = rediger(rapports, manquants, premiere);
        return {{"etat", etat}, {"premiere", premiere}, {"rapports", rapports.empty() ? json::object() : json(rapports)}, {"manquants", manquants.empty() ? json::object() : json(manquants)},
                {"reponse", reponse}, {"jetons", jetons.load()}, {"suivi", suivi}};
    }
};

int main(int n, char** a) {
    curl_global_init(CURL_GLOBAL_DEFAULT);
    const std::string_view role = n > 1 ? a[1] : "";
    if (role == "agent" && n == 3) {
        const int port = std::stoi(a[2]);
        Specialiste agent(port);
        http::servir(reglage("ADRESSE", "127.0.0.1"), port, OCTETS_MAX, [] {}, [&](const http::Requete& r) { agent.repondre(r); });
        return 1;
    }
    if (role != "superviseur") {
        std::println(stderr, "Usage : equipe agent PORT | equipe superviseur");
        return 1;
    }
    for (std::string ligne; std::getline(std::cin, ligne);) {
        const auto demande = json::parse(ligne, nullptr, false);
        if (demande.is_object()) std::cout << Superviseur(demande).conduire().dump() << std::endl;
        else std::println(stderr, "demande illisible");
    }
}
