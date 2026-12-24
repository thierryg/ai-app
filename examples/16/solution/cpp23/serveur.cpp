// Serveur MCP, révision 2026-07-28. Sans argument : entrée et sortie standard. « http PORT » : Streamable HTTP.
#include <algorithm>
#include <arpa/inet.h>
#include <chrono>
#include <cstdlib>
#include <filesystem>
#include <format>
#include <fstream>
#include <iostream>
#include <map>
#include <mutex>
#include <nlohmann/json.hpp>
#include <openssl/crypto.h>
#include <openssl/hmac.h>
#include <openssl/rand.h>
#include <optional>
#include <print>
#include <ranges>
#include <set>
#include <sstream>
#include <string>
#include <sys/socket.h>
#include <thread>
#include <unistd.h>
#include <vector>

using json = nlohmann::ordered_json;
namespace fs = std::filesystem;
using namespace std::string_literals;
using std::string;

const string VERSION = "2026-07-28", P = "io.modelcontextprotocol/", DESCRIPTION = "/.well-known/oauth-protected-resource/mcp";
constexpr std::size_t OCTETS_MAX = 1 << 20, FIN_JOURNAL = 4000;

// Une erreur de protocole : la demande elle-même est mauvaise.
struct Erreur {
    int code;
    string message;
    json data = nullptr;
};
struct DroitManquant {
    string droit;
};
struct Identite {
    string nom;
    std::set<string> droits;
};

string reglage(const char* nom, const string& defaut = "") {
    const char* v = std::getenv(nom);
    return v ? v : defaut;
}

std::set<string> mots(const string& texte) {
    std::istringstream flux(texte);
    return {std::istream_iterator<string>(flux), {}};
}

double maintenant() { return std::chrono::duration<double>(std::chrono::system_clock::now().time_since_epoch()).count(); }

// Lecture prudente : un champ absent ou d'un autre type donne « défaut », jamais une exception.
const json& champ(const json& o, const string& nom) {
    static const json rien;
    return o.is_object() && o.contains(nom) ? o.at(nom) : rien;
}
string texte_de(const json& o, const string& nom) {
    const json& v = champ(o, nom);
    return v.is_string() ? v.get<string>() : "";
}

// ---- Jetons signés : la même fonction sert au jeton d'accès et à l'état confié au client ----

const string ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_";

string b64(const string& octets) {
    string sortie;
    unsigned n = 0;
    int bits = 0;
    for (unsigned char o : octets) {
        n = n << 8 | o;
        for (bits += 8; bits >= 6;) sortie += ALPHABET[n >> (bits -= 6) & 63];
        n &= (1u << bits) - 1;
    }
    if (bits) sortie += ALPHABET[n << (6 - bits) & 63];
    return sortie;
}

// Accepte les deux alphabets, avec ou sans remplissage : l'en-tête Mcp-Name emploie l'autre.
std::optional<string> deb64(string texte) {
    while (texte.ends_with('=')) texte.pop_back();
    if (texte.size() % 4 == 1) return {};
    string sortie;
    unsigned n = 0;
    int bits = 0;
    for (char c : texte) {
        auto rang = ALPHABET.find(c == '+' ? '-' : c == '/' ? '_' : c);
        if (rang == string::npos) return {};
        n = n << 6 | static_cast<unsigned>(rang);
        if ((bits += 6) >= 8) {
            sortie += static_cast<char>(n >> (bits -= 8) & 255);
            n &= (1u << bits) - 1;
        }
    }
    return sortie;
}

string signature(const string& texte, const string& cle) {
    unsigned char s[EVP_MAX_MD_SIZE];
    unsigned taille = 0;
    HMAC(EVP_sha256(), cle.data(), static_cast<int>(cle.size()), reinterpret_cast<const unsigned char*>(texte.data()), texte.size(), s, &taille);
    return {reinterpret_cast<char*>(s), taille};
}

string signer(const json& charge, const string& cle) {
    string texte = b64(R"({"alg":"HS256","typ":"JWT"})") + "." + b64(charge.dump());
    return texte + "." + b64(signature(texte, cle));
}

// Rend la charge, ou rien. L'algorithme est imposé ici : celui que propose le jeton ne nous engage pas.
std::optional<json> ouvrir(const string& jeton, const string& cle) {
    auto a = jeton.find('.'), b = jeton.rfind('.');
    if (a == string::npos || a == b) return {};
    auto entete = deb64(jeton.substr(0, a)), charge = deb64(jeton.substr(a + 1, b - a - 1)), signe = deb64(jeton.substr(b + 1));
    if (!entete || !charge || !signe || texte_de(json::parse(*entete, nullptr, false), "alg") != "HS256") return {};
    string attendue = signature(jeton.substr(0, b), cle);
    if (signe->size() != attendue.size() || CRYPTO_memcmp(signe->data(), attendue.data(), attendue.size()) != 0) return {};
    json contenu = json::parse(*charge, nullptr, false);
    const json& fin = champ(contenu, "exp");
    if (!fin.is_number() || fin.get<double>() <= maintenant()) return {};
    return contenu;
}

// ---- Le métier ----

fs::path donnees() { return reglage("DONNEES"); }

string lire_fichier(const fs::path& chemin) {
    std::ifstream f(chemin, std::ios::binary);
    if (!f) throw std::runtime_error("illisible : " + chemin.string());
    return {std::istreambuf_iterator<char>(f), {}};
}

// Le numéro rend l'action unique, même si la demande est rejouée.
string redemarrer(const string& service, const string& qui, const string& numero) {
    static std::mutex verrou;
    std::scoped_lock garde(verrou);
    std::ifstream deja(donnees() / "actions.jsonl");
    for (string ligne; std::getline(deja, ligne);)
        if (texte_de(json::parse(ligne), "numero") == numero) return service + " : redémarrage déjà fait";
    std::ofstream f(donnees() / "actions.jsonl", std::ios::app);
    f << json{{"service", service}, {"qui", qui}, {"numero", numero}}.dump() << std::endl;
    if (!f) throw std::runtime_error("action non enregistrée");
    return service + " : redémarrage demandé";
}

const std::map<string, string> DROITS{{"etat_service", "lire"}, {"redemarrer_service", "agir"}};

const json& outils() {
    static const json schema = {{"type", "object"}, {"required", {"service"}}, {"additionalProperties", false},
        {"properties", {{"service", {{"type", "string"}, {"description", "Nom du service, par exemple atlas"}}}}}};
    static const json liste = json::array({
        {{"name", "etat_service"}, {"title", "État d'un service"}, {"description", "Donne l'état d'un service. Ne change rien."},
         {"inputSchema", schema}, {"annotations", {{"readOnlyHint", true}}}},
        {{"name", "redemarrer_service"}, {"title", "Redémarrer un service"}, {"description", "Redémarre un service, après l'accord d'une personne."},
         {"inputSchema", schema}, {"annotations", {{"readOnlyHint", false}, {"destructiveHint", true}}}}});
    return liste;
}

json texte(const string& message, bool erreur = false) {
    json bloc = {{"type", "text"}, {"text", message}};
    return {{"content", json::array({bloc})}, {"isError", erreur}};
}

json appeler(const json& params, const json& client, const Identite& qui) {
    const string nom = texte_de(params, "name");
    auto droit = DROITS.find(nom);
    if (droit == DROITS.end()) throw Erreur{-32602, "outil inconnu"};
    if (!qui.droits.contains(droit->second)) throw DroitManquant{droit->second};
    const auto connus = json::parse(lire_fichier(donnees() / "services.json")).get<std::map<string, string>>();
    const json& arguments = champ(params, "arguments");
    const string service = texte_de(arguments, "service");
    if (arguments.size() != 1 || !connus.contains(service)) {                 // Le modèle peut se corriger.
        string noms;
        for (const auto& [n, _] : connus) noms += (noms.empty() ? "" : ", ") + n;
        return texte("Service inconnu. Services : " + noms, true);
    }
    if (nom == "etat_service") return texte(service + " : " + connus.at(service));
    const string cle = reglage("SECRET_ETAT");
    if (!params.contains("requestState")) {                                   // Premier passage : demander.
        if (!client.contains("elicitation"))
            throw Erreur{-32021, "ce client ne sait pas interroger une personne", {{"requiredCapabilities", {{"elicitation", json::object()}}}}};
        unsigned char hasard[8];
        if (RAND_bytes(hasard, sizeof hasard) != 1) throw std::runtime_error("pas de hasard");
        string numero;
        for (unsigned char o : hasard) numero += std::format("{:02x}", o);
        const json etat = {{"qui", qui.nom}, {"service", service}, {"numero", numero}, {"exp", maintenant() + std::stod(reglage("DUREE_ETAT", "300"))}};
        const json formulaire = {{"type", "object"}, {"properties", {{"confirmer", {{"type", "boolean"}, {"title", "Je confirme"}}}}}, {"required", {"confirmer"}}};
        const json question = {{"mode", "form"}, {"message", "Redémarrer " + service + " ?"}, {"requestedSchema", formulaire}};
        return {{"resultType", "input_required"}, {"requestState", signer(etat, cle)},
                {"inputRequests", {{"accord", {{"method", "elicitation/create"}, {"params", question}}}}}};
    }
    const auto etat = ouvrir(texte_de(params, "requestState"), cle);          // Second passage : l'état revient du client.
    if (!etat || texte_de(*etat, "qui") != qui.nom || texte_de(*etat, "service") != service)
        throw Erreur{-32602, "état refusé : falsifié, périmé, ou émis pour une autre demande"};
    const json& accord = champ(champ(params, "inputResponses"), "accord");
    if (texte_de(accord, "action") != "accept" || champ(champ(accord, "content"), "confirmer") != json(true))
        return texte(service + " : annulé, la personne n'a pas confirmé");
    return texte(redemarrer(service, qui.nom, texte_de(*etat, "numero")));
}

std::set<string> journaux() {
    std::set<string> noms;
    for (const auto& f : fs::directory_iterator(donnees() / "journaux"))
        if (f.symlink_status().type() == fs::file_type::regular && f.path().extension() == ".log") noms.insert(f.path().filename());
    return noms;
}

json lire(const string& uri) {
    for (const auto& nom : journaux()) {                                      // On cherche dans une liste : aucun chemin n'est construit avec l'URI.
        if (uri != "journal:///" + nom) continue;
        string octets = lire_fichier(donnees() / "journaux" / nom);
        if (octets.size() > FIN_JOURNAL) {
            octets.erase(0, octets.size() - FIN_JOURNAL);
            octets.erase(0, octets.find('\n') + 1);
        }
        const json contenu = {{"uri", uri}, {"mimeType", "text/plain"}, {"text", octets}};
        return {{"contents", json::array({contenu})}};
    }
    throw Erreur{-32602, "ressource inconnue", {{"uri", uri}}};
}

// ---- Le protocole : une demande entre, une réponse sort, rien n'est retenu entre les deux ----

json cache(json resultat, const string& portee) {
    resultat["ttlMs"] = 60000;
    resultat["cacheScope"] = portee;
    return resultat;
}

json repondre(const string& methode, const json& params, const json& client, const Identite& qui) {
    if (methode == "server/discover")
        return cache({{"supportedVersions", json::array({VERSION})}, {"capabilities", {{"tools", json::object()}, {"resources", json::object()}}},
                      {"instructions", "Supervision des services. Lire l'état avant de redémarrer."}}, "public");
    if (methode == "tools/list") {
        json permis = json::array();
        for (const auto& o : outils())
            if (qui.droits.contains(DROITS.at(o.at("name")))) permis.push_back(o);
        return cache({{"tools", permis}}, "private");
    }
    if (methode == "tools/call") return appeler(params, client, qui);
    if (methode == "resources/list") {
        json liste = json::array();
        for (const auto& nom : journaux()) liste.push_back({{"uri", "journal:///" + nom}, {"name", nom}, {"mimeType", "text/plain"}});
        return cache({{"resources", liste}}, "private");
    }
    if (methode == "resources/read") return cache(lire(texte_de(params, "uri")), "private");
    throw Erreur{-32601, "méthode inconnue en version " + VERSION};
}

// Vérifie l'enveloppe, puis répond. Une notification ne rend rien.
std::optional<json> valider(const json& message, json& reponse, const Identite& qui) {
    const string methode = texte_de(message, "method");
    if (texte_de(message, "jsonrpc") != "2.0" || methode.empty()) throw Erreur{-32600, "message JSON-RPC attendu"};
    if (!message.contains("id")) return {};
    const json& id = message.at("id");
    if (!id.is_string() && !id.is_number_integer()) throw Erreur{-32600, "id doit être un texte ou un entier"};
    reponse["id"] = id;                                                       // Inconnu, il est omis : le schéma n'admet pas null.
    const json &params = champ(message, "params"), &meta = champ(params, "_meta"), &client = champ(meta, P + "clientCapabilities");
    const json& version = champ(meta, P + "protocolVersion");
    if ((methode == "initialize" && version.is_null()) || (version.is_string() && version != VERSION))   // Un client ancien doit comprendre pourquoi.
        throw Erreur{-32022, "version non prise en charge ; ce serveur parle : " + VERSION,
                     {{"supported", json::array({VERSION})}, {"requested", version.is_string() ? version.get<string>() : texte_de(params, "protocolVersion")}}};
    if (!version.is_string() || !client.is_object()) throw Erreur{-32602, "_meta doit porter protocolVersion et clientCapabilities"};
    return repondre(methode, params, client, qui);
}

struct Reponse {
    int statut;
    std::optional<json> corps = {};
    string entetes = {};
};

Reponse traiter(const json& message, const Identite& qui) {
    const auto debut = std::chrono::steady_clock::now();
    json r = {{"jsonrpc", "2.0"}};
    int statut = 200;
    string verdict = "ok";
    try {
        if (auto resultat = valider(message, r, qui)) {
            if (resultat->contains("resultType")) verdict = "demande";
            else (*resultat)["resultType"] = "complete";
            if (champ(*resultat, "isError") == json(true)) verdict = "erreur_outil";
            (*resultat)["_meta"] = {{P + "serverInfo", {{"name", "supervision"}, {"version", "1.0.0"}}}};
            r["result"] = *resultat;
        } else {
            statut = 202;
        }
    } catch (const Erreur& e) {
        verdict = std::to_string(e.code);
        statut = e.code == -32601 ? 404 : 400;
        r["error"] = {{"code", e.code}, {"message", e.message}};
        if (!e.data.is_null()) r["error"]["data"] = e.data;
    } catch (const DroitManquant& e) {
        verdict = "droit_manquant";
        statut = 403;
        r["error"] = {{"code", 403}, {"message", "droit manquant : " + e.droit}, {"data", {{"droit", e.droit}}}};
    } catch (const std::exception& e) {                                       // Le détail reste chez nous.
        std::println(stderr, "{}", e.what());
        verdict = "interne";
        statut = 500;
        r["error"] = {{"code", -32603}, {"message", "erreur interne"}};
    }
    const json& params = champ(message, "params");
    const auto ms = std::chrono::duration_cast<std::chrono::milliseconds>(std::chrono::steady_clock::now() - debut).count();
    const json audit = {{"audit", champ(message, "method")}, {"cible", params.contains("name") ? params["name"] : champ(params, "uri")},
                        {"qui", qui.nom}, {"verdict", verdict}, {"ms", ms}};
    std::println(stderr, "{}", audit.dump());
    return statut == 202 ? Reponse{202} : Reponse{statut, r};
}

const json MAUVAIS_JSON = {{"jsonrpc", "2.0"}, {"error", {{"code", -32700}, {"message", "JSON illisible"}}}};

void stdio() {
    const Identite qui{"local", mots(reglage("DROITS", "lire"))};             // Pas de jeton : le poste a lancé ce programme.
    for (string ligne; std::getline(std::cin, ligne);) {
        const json message = json::parse(ligne, nullptr, false);
        const auto reponse = message.is_discarded() ? MAUVAIS_JSON : traiter(message, qui).corps;
        if (reponse) std::cout << reponse->dump(-1, ' ', false, json::error_handler_t::replace) << std::endl;
    }
}

// ---- Le transport HTTP : une connexion, une demande, un fil ----

class Connexion {                                                             // Le descripteur se ferme seul, quoi qu'il arrive.
    int fd_;
    string tampon_;

    bool recevoir() {
        char bloc[4096];
        const ssize_t n = recv(fd_, bloc, sizeof bloc, 0);
        if (n > 0) tampon_.append(bloc, static_cast<std::size_t>(n));
        return n > 0;
    }

public:
    explicit Connexion(int fd) : fd_(fd) {
        const timeval delai{10, 0};
        setsockopt(fd_, SOL_SOCKET, SO_RCVTIMEO, &delai, sizeof delai);
    }
    Connexion(Connexion&& autre) noexcept : fd_(std::exchange(autre.fd_, -1)), tampon_(std::move(autre.tampon_)) {}
    Connexion& operator=(Connexion&&) = delete;
    ~Connexion() {
        if (fd_ >= 0) close(fd_);
    }
    std::optional<string> jusqu_a(const string& marque, std::size_t maximum) {
        std::size_t position;
        while ((position = tampon_.find(marque)) == string::npos)
            if (tampon_.size() > maximum || !recevoir()) return {};
        string debut = tampon_.substr(0, position);
        tampon_.erase(0, position + marque.size());
        return debut;
    }
    std::optional<string> octets(std::size_t n) {
        while (tampon_.size() < n)
            if (!recevoir()) return {};
        return tampon_.substr(0, n);
    }
    void envoyer(const string& texte) const {
        for (std::size_t fait = 0; fait < texte.size();) {
            const ssize_t n = send(fd_, texte.data() + fait, texte.size() - fait, MSG_NOSIGNAL);
            if (n <= 0) return;
            fait += static_cast<std::size_t>(n);
        }
    }
};

string minuscules(string t) {
    std::ranges::transform(t, t.begin(), [](unsigned char c) { return std::tolower(c); });
    return t;
}

struct Demande {
    string methode, chemin;
    std::map<string, string> entetes;

    explicit Demande(const string& texte) {
        std::istringstream flux(texte);
        flux >> methode >> chemin;
        string ligne;
        std::getline(flux, ligne);
        while (std::getline(flux, ligne)) {
            const auto deux = ligne.find(':');
            if (deux == string::npos) continue;
            const auto debut = ligne.find_first_not_of(" \t", deux + 1), fin = ligne.find_last_not_of(" \t\r");
            entetes[minuscules(ligne.substr(0, deux))] = debut == string::npos || fin < debut ? "" : ligne.substr(debut, fin - debut + 1);
        }
    }
    std::optional<string> entete(const string& nom) const {
        auto e = entetes.find(minuscules(nom));
        return e == entetes.end() ? std::nullopt : std::optional(e->second);
    }
};

std::optional<string> entete_mcp(const std::optional<string>& v) {
    return v && v->starts_with("=?base64?") && v->ends_with("?=") && v->size() >= 11 ? deb64(v->substr(9, v->size() - 11)) : v;
}

// L'en-tête sert aux intermédiaires, le corps sert au serveur : ils doivent dire la même chose.
string ecart(const json& message, const Demande& d) {
    const string methode = texte_de(message, "method");
    if (!message.is_object() || !message.contains("id") || methode == "initialize") return "";
    const json& params = champ(message, "params");
    const string source = methode == "tools/call" || methode == "prompts/get" ? "name" : methode == "resources/read" ? "uri" : "";
    const std::tuple<string, std::optional<string>, json> controles[] = {
        {"MCP-Protocol-Version", d.entete("MCP-Protocol-Version"), champ(champ(params, "_meta"), P + "protocolVersion")},
        {"Mcp-Method", d.entete("Mcp-Method"), champ(message, "method")},
        {"Mcp-Name", entete_mcp(d.entete("Mcp-Name")), champ(params, source)}};
    for (const auto& [nom, recu, valeur] : controles)
        if (!valeur.is_null() && (!recu || valeur != json(*recu))) return "l'en-tête " + nom + " manque ou contredit le corps";
    return "";
}

// RFC 6750 et 9728 : le refus dit où obtenir un jeton, et avec quels droits.
string defi(const string& droits, const string& erreur) {
    const string ressource = reglage("RESSOURCE"), racine = ressource.substr(0, ressource.find('/', ressource.find("//") + 2));
    return std::format("WWW-Authenticate: Bearer resource_metadata=\"{}{}\", scope=\"{}\"{}\r\n", racine, DESCRIPTION, droits,
                       erreur.empty() ? "" : ", error=\"" + erreur + "\"");
}

std::optional<Identite> identifier(const std::optional<string>& autorisation) {
    if (!autorisation || !minuscules(*autorisation).starts_with("bearer ")) return {};
    const auto c = ouvrir(autorisation->substr(7), reglage("SECRET_JETONS"));
    if (!c || texte_de(*c, "sub").empty() || texte_de(*c, "iss") != reglage("EMETTEUR") || texte_de(*c, "aud") != reglage("RESSOURCE"))
        return {};                                                            // Un jeton destiné à un autre service ne vaut rien ici.
    return Identite{texte_de(*c, "sub"), mots(texte_de(*c, "scope"))};
}

std::optional<Reponse> repondre_http(Connexion& c) {
    const auto tete = c.jusqu_a("\r\n\r\n", 32 * 1024);                       // Des en-têtes sans fin ne rempliront pas la mémoire.
    if (!tete) return {};
    const Demande d(*tete);
    if (d.methode == "GET" && d.chemin == DESCRIPTION)
        return Reponse{200, json{{"resource", reglage("RESSOURCE")}, {"authorization_servers", json::array({reglage("EMETTEUR")})},
                                 {"scopes_supported", json::array({"lire"})}, {"bearer_methods_supported", json::array({"header"})}}};
    if (d.chemin != "/mcp") return Reponse{404};
    if (d.methode != "POST") return Reponse{405, {}, "Allow: POST\r\n"};
    if (const auto o = d.entete("Origin"); o && !("," + reglage("ORIGINES") + ",").contains("," + *o + ","))
        return Reponse{403};                                                  // Une page web hostile, dans le navigateur d'un collègue.
    const auto autorisation = d.entete("Authorization");
    const auto qui = identifier(autorisation);
    if (!qui) return Reponse{401, {}, defi("lire", autorisation ? "invalid_token" : "")};
    const string taille = d.entete("Content-Length").value_or("");
    if (taille.empty() || taille.size() > 12 || !std::ranges::all_of(taille, [](unsigned char x) { return std::isdigit(x); })) return Reponse{411};
    if (std::stoull(taille) > OCTETS_MAX) return Reponse{413};
    const auto octets = c.octets(std::stoull(taille));
    if (!octets) return {};
    const json message = json::parse(*octets, nullptr, false);
    if (message.is_discarded()) return Reponse{400, MAUVAIS_JSON};
    if (const string faute = ecart(message, d); !faute.empty())
        return Reponse{400, json{{"jsonrpc", "2.0"}, {"id", message["id"]}, {"error", {{"code", -32020}, {"message", faute}}}}};
    Reponse r = traiter(message, *qui);
    if (r.statut == 403) {
        auto droits = qui->droits;
        droits.insert((*r.corps)["error"]["data"]["droit"]);
        string liste;
        for (const auto& x : droits) liste += (liste.empty() ? "" : " ") + x;
        r.entetes = defi(liste, "insufficient_scope");
    }
    return r;
}

void servir(Connexion c) try {
    if (const auto r = repondre_http(c)) {
        const string corps = r->corps ? r->corps->dump(-1, ' ', false, json::error_handler_t::replace) : "";
        c.envoyer(std::format("HTTP/1.1 {} X\r\n{}{}Content-Length: {}\r\nConnection: close\r\n\r\n{}", r->statut, r->entetes,
                              corps.empty() ? "" : "Content-Type: application/json\r\n", corps.size(), corps));
    }
} catch (const std::exception& e) {
    std::println(stderr, "{}", e.what());                                     // Une connexion fautive n'emporte pas le serveur.
}

int main(int argc, char** argv) {
    if (argc != 3 || argv[1] != "http"s) {
        stdio();
        return 0;
    }
    const int ecoute = socket(AF_INET, SOCK_STREAM, 0), oui = 1;
    setsockopt(ecoute, SOL_SOCKET, SO_REUSEADDR, &oui, sizeof oui);
    sockaddr_in a{};
    a.sin_family = AF_INET;
    a.sin_port = htons(static_cast<std::uint16_t>(std::stoi(argv[2])));
    if (inet_pton(AF_INET, reglage("ADRESSE", "127.0.0.1").c_str(), &a.sin_addr) != 1 ||
        bind(ecoute, reinterpret_cast<sockaddr*>(&a), sizeof a) != 0 || listen(ecoute, 64) != 0) {
        std::perror("écoute");
        return 1;
    }
    std::println(stderr, "prêt");
    while (true)
        if (const int fd = accept(ecoute, nullptr, nullptr); fd >= 0) std::thread(servir, Connexion(fd)).detach();
}
