// La mémoire d'un agent dans un fichier SQLite, avec l'interface C de SQLite et des objets qui se ferment seuls (C++23).
#include <curl/curl.h>
#include <sqlite3.h>

#include <algorithm>
#include <array>
#include <cstdlib>
#include <format>
#include <functional>
#include <iostream>
#include <map>
#include <memory>
#include <nlohmann/json.hpp>
#include <optional>
#include <print>
#include <set>
#include <stdexcept>
#include <string>
#include <tuple>
#include <vector>

using json = nlohmann::json;                                     // Les clés y sont triées : deux appels égaux donnent le même texte.

struct Refus : std::runtime_error { using runtime_error::runtime_error; };
struct Injoignable : std::runtime_error { using runtime_error::runtime_error; };

constexpr std::array tables{"messages", "resumes", "faits", "etapes"};
constexpr const char* schema = R"(
PRAGMA journal_mode = WAL; PRAGMA synchronous = FULL; PRAGMA secure_delete = ON;
CREATE TABLE IF NOT EXISTS messages (utilisateur TEXT, fil TEXT, numero INTEGER, role TEXT, texte TEXT, jour INTEGER, PRIMARY KEY (utilisateur, fil, numero));
CREATE TABLE IF NOT EXISTS resumes  (utilisateur TEXT, fil TEXT, jusqua INTEGER, texte TEXT, PRIMARY KEY (utilisateur, fil));
CREATE TABLE IF NOT EXISTS faits    (utilisateur TEXT, sujet TEXT, valeur TEXT, source TEXT, debut INTEGER, fin INTEGER, PRIMARY KEY (utilisateur, sujet, debut));
CREATE TABLE IF NOT EXISTS etapes   (utilisateur TEXT, mission TEXT, numero INTEGER, appel TEXT, resultat TEXT, PRIMARY KEY (utilisateur, mission, numero));)";

class Base {
    std::unique_ptr<sqlite3, decltype(&sqlite3_close)> base_{nullptr, sqlite3_close};

    [[noreturn]] void echouer() const { throw std::runtime_error(std::format("SQLite : {}", sqlite3_errmsg(base_.get()))); }

public:
    explicit Base(const char* chemin) {
        sqlite3* brut = nullptr;
        const int code = sqlite3_open(chemin, &brut);
        base_.reset(brut);                                       // Même en cas d'échec, SQLite demande de fermer.
        if (code != SQLITE_OK) echouer();
        lancer(schema);
    }

    void lancer(const char* sql) const {
        if (sqlite3_exec(base_.get(), sql, nullptr, nullptr, nullptr) != SQLITE_OK) echouer();
    }

    // Chaque « ? » reçoit sa valeur par un appel séparé : une valeur ne peut pas devenir du SQL.
    std::vector<json> lire(const std::string& sql, const std::vector<json>& valeurs = {}) const {
        sqlite3_stmt* brut = nullptr;
        if (sqlite3_prepare_v2(base_.get(), sql.c_str(), -1, &brut, nullptr) != SQLITE_OK) echouer();
        const std::unique_ptr<sqlite3_stmt, decltype(&sqlite3_finalize)> requete(brut, sqlite3_finalize);
        for (int i = 0; const auto& valeur : valeurs) {
            ++i;
            if (valeur.is_null()) sqlite3_bind_null(brut, i);
            else if (valeur.is_number()) sqlite3_bind_int64(brut, i, valeur.get<sqlite3_int64>());
            else {
                const auto& texte = valeur.get_ref<const std::string&>();
                sqlite3_bind_text(brut, i, texte.data(), static_cast<int>(texte.size()), SQLITE_TRANSIENT);
            }
        }
        std::vector<json> lignes;
        int code;
        while ((code = sqlite3_step(brut)) == SQLITE_ROW) {
            json ligne = json::object();
            for (int c = 0; c < sqlite3_column_count(brut); ++c) {
                const char* nom = sqlite3_column_name(brut, c);
                if (sqlite3_column_type(brut, c) == SQLITE_INTEGER) ligne[nom] = sqlite3_column_int64(brut, c);
                else if (sqlite3_column_type(brut, c) == SQLITE_NULL) ligne[nom] = nullptr;
                else ligne[nom] = std::string(reinterpret_cast<const char*>(sqlite3_column_text(brut, c)), static_cast<size_t>(sqlite3_column_bytes(brut, c)));
            }
            lignes.push_back(std::move(ligne));
        }
        if (code != SQLITE_DONE) echouer();
        return lignes;
    }

    std::optional<json> une(const std::string& sql, const std::vector<json>& valeurs = {}) const {
        auto lignes = lire(sql, valeurs);
        return lignes.empty() ? std::nullopt : std::optional(std::move(lignes.front()));
    }

    int changer(const std::string& sql, const std::vector<json>& valeurs) const {
        lire(sql, valeurs);
        return sqlite3_changes(base_.get());
    }
};

// Tout, ou rien : sans appel à « valider », le destructeur annule.
class Transaction {
    const Base& base_;
    bool validee_ = false;

public:
    explicit Transaction(const Base& base) : base_(base) { base_.lancer("BEGIN IMMEDIATE"); }
    Transaction(const Transaction&) = delete;
    Transaction& operator=(const Transaction&) = delete;
    ~Transaction() {
        if (!validee_) try { base_.lancer("ROLLBACK"); } catch (const std::exception&) {}
    }
    void valider() {
        base_.lancer("COMMIT");
        validee_ = true;
    }
};

static std::string texte(const json& d, const char* nom) { return d.at(nom).get<std::string>(); }
static long entier(const json& d, const char* nom) { return d.at(nom).get<long>(); }

// ---- Conversations ----

static json ecrire(const Base& base, const json& d) {
    const json qui = texte(d, "utilisateur"), fil = texte(d, "fil");
    Transaction transaction(base);
    long numero = base.une("SELECT coalesce(max(numero), 0) + 1 AS n FROM messages WHERE utilisateur = ? AND fil = ?", {qui, fil})->at("n");
    if (const auto resume = base.une("SELECT jusqua FROM resumes WHERE utilisateur = ? AND fil = ?", {qui, fil})) numero = std::max(numero, entier(*resume, "jusqua") + 1);
    base.changer("INSERT INTO messages VALUES (?, ?, ?, ?, ?, ?)", {qui, fil, numero, texte(d, "role"), texte(d, "texte"), entier(d, "jour")});
    transaction.valider();
    return {{"numero", numero}};
}

static json resumer(const Base& base, const json& d) {
    base.changer("INSERT INTO resumes VALUES (?, ?, ?, ?) ON CONFLICT DO UPDATE SET jusqua = excluded.jusqua, texte = excluded.texte",
                 {texte(d, "utilisateur"), texte(d, "fil"), entier(d, "jusqua"), texte(d, "texte")});
    return {{"resume", true}};
}

static json contexte(const Base& base, const json& d) {
    const json qui = texte(d, "utilisateur"), fil = texte(d, "fil");
    const json resume = base.une("SELECT jusqua, texte FROM resumes WHERE utilisateur = ? AND fil = ?", {qui, fil}).value_or(json{{"jusqua", 0}, {"texte", ""}});
    const auto lignes = base.lire("SELECT numero, role, texte FROM messages WHERE utilisateur = ? AND fil = ? AND numero > ? ORDER BY numero DESC", {qui, fil, resume["jusqua"]});
    if (lignes.empty() && texte(resume, "texte").empty()) throw Refus("fil inconnu");
    long place = entier(d, "octets") - static_cast<long>(texte(resume, "texte").size());
    std::vector<json> gardes;
    for (const auto& ligne : lignes) {
        place -= static_cast<long>(texte(ligne, "texte").size());
        if (place < 0) break;
        gardes.push_back(ligne);
    }
    std::ranges::reverse(gardes);
    return {{"resume", resume["texte"]}, {"messages", gardes}, {"laisses", lignes.size() - gardes.size()}};
}

// ---- Faits datés ----

static json retenir(const Base& base, const json& d) {
    const json qui = texte(d, "utilisateur"), sujet = texte(d, "sujet"), jour = entier(d, "jour");
    const std::string valeur = texte(d, "valeur"), source = texte(d, "source");
    Transaction transaction(base);
    const auto avant = base.une("SELECT debut, valeur, source FROM faits WHERE utilisateur = ? AND sujet = ? AND debut <= ? ORDER BY debut DESC LIMIT 1", {qui, sujet, jour});
    const json apres = base.une("SELECT min(debut) AS d FROM faits WHERE utilisateur = ? AND sujet = ? AND debut > ?", {qui, sujet, jour})->at("d");
    if (avant && avant->at("valeur") == valeur) return {{"effet", "deja su"}};
    if (avant && avant->at("source") == "utilisateur" && source != "utilisateur") return {{"effet", "refuse"}};
    if (avant) base.changer("UPDATE faits SET fin = ? WHERE utilisateur = ? AND sujet = ? AND debut = ?", {jour, qui, sujet, avant->at("debut")});
    base.changer("INSERT INTO faits VALUES (?, ?, ?, ?, ?, ?) ON CONFLICT DO UPDATE SET valeur = excluded.valeur, source = excluded.source, fin = excluded.fin",
                 {qui, sujet, valeur, source, jour, apres});
    transaction.valider();
    return {{"effet", avant ? "remplace" : "nouveau"}};
}

// Les mots d'au moins quatre octets. Les lettres accentuées comptent ; seules les majuscules sans accent sont réduites.
static std::set<std::string> mots(const std::string& phrase) {
    std::set<std::string> trouves;
    std::string mot;
    for (const char c : phrase + " ") {
        const auto o = static_cast<unsigned char>(c);
        if (c >= 'A' && c <= 'Z') mot += static_cast<char>(c + ('a' - 'A'));
        else if ((c >= 'a' && c <= 'z') || (c >= '0' && c <= '9') || o >= 0x80) mot += c;
        else {
            if (mot.size() >= 4) trouves.insert(mot);
            mot.clear();
        }
    }
    return trouves;
}

static json rappeler(const Base& base, const json& d) {
    const auto question = mots(texte(d, "question"));
    const long jour = entier(d, "jour"), limite = entier(d, "limite");
    std::vector<std::tuple<long, long, std::string, json>> trouves;
    for (const auto& fait : base.lire("SELECT sujet, valeur, source, debut AS depuis FROM faits WHERE utilisateur = ? AND debut <= ? AND (fin IS NULL OR fin > ?)",
                                      {texte(d, "utilisateur"), jour, jour})) {
        const auto communs = std::ranges::count_if(mots(texte(fait, "sujet") + " " + texte(fait, "valeur")), [&](const auto& m) { return question.contains(m); });
        if (communs > 0) trouves.emplace_back(-communs, -entier(fait, "depuis"), texte(fait, "sujet"), fait);
    }
    std::ranges::sort(trouves);
    json souvenirs = json::array();
    for (const auto& trouve : trouves) {
        if (static_cast<long>(souvenirs.size()) >= limite) break;
        souvenirs.push_back(std::get<3>(trouve));
    }
    return {{"souvenirs", souvenirs}};
}

// ---- Missions reprenables ----

static size_t recevoir(const char* donnees, size_t taille, size_t nombre, std::string* sortie) {
    sortie->append(donnees, taille * nombre);
    return taille * nombre;
}

static std::string encoder(const std::string& valeur) {
    const std::unique_ptr<char, decltype(&curl_free)> code(curl_easy_escape(nullptr, valeur.c_str(), static_cast<int>(valeur.size())), curl_free);
    if (!code) throw std::bad_alloc();
    return code.get();
}

static json appeler(const json& etape, const std::string& cle) {
    const std::unique_ptr<CURL, decltype(&curl_easy_cleanup)> curl(curl_easy_init(), curl_easy_cleanup);
    const char* racine = std::getenv("OUTILS_URL");
    const std::string url = std::format("{}/outils/{}", racine ? racine : "", encoder(texte(etape, "outil"))), corps = etape.at("arguments").dump();
    std::string reponse;
    curl_slist* brut = curl_slist_append(nullptr, "Content-Type: application/json");
    brut = curl_slist_append(brut, ("Idempotency-Key: " + cle).c_str());
    const std::unique_ptr<curl_slist, decltype(&curl_slist_free_all)> entetes(brut, curl_slist_free_all);
    curl_easy_setopt(curl.get(), CURLOPT_URL, url.c_str());
    curl_easy_setopt(curl.get(), CURLOPT_HTTPHEADER, entetes.get());
    curl_easy_setopt(curl.get(), CURLOPT_POSTFIELDS, corps.c_str());
    curl_easy_setopt(curl.get(), CURLOPT_WRITEFUNCTION, recevoir);
    curl_easy_setopt(curl.get(), CURLOPT_WRITEDATA, &reponse);
    curl_easy_setopt(curl.get(), CURLOPT_TIMEOUT, 30L);
    long code = 0;
    if (curl_easy_perform(curl.get()) != CURLE_OK) throw Injoignable("outil injoignable");
    curl_easy_getinfo(curl.get(), CURLINFO_RESPONSE_CODE, &code);
    json resultat = json::parse(reponse, nullptr, false);
    if (code != 200 || resultat.is_discarded()) throw Injoignable("outil injoignable");
    return resultat;
}

static json mission(const Base& base, const json& d) {
    const json qui = texte(d, "utilisateur"), nom = texte(d, "mission");
    json resultats = json::array();
    int executees = 0, reprises = 0, numero = 0;
    for (const auto& etape : d.at("etapes")) {
        ++numero;
        const std::string appel = etape.dump();
        const auto connue = base.une("SELECT appel, resultat FROM etapes WHERE utilisateur = ? AND mission = ? AND numero = ?", {qui, nom, numero});
        if (connue && connue->at("appel") != appel) throw Refus("cette mission existe déjà, avec d'autres étapes");
        if (connue && !connue->at("resultat").is_null()) {
            resultats.push_back(json::parse(texte(*connue, "resultat")));
            continue;
        }
        if (connue) ++reprises;                                  // Douteuse : commencée, jamais confirmée.
        else base.changer("INSERT INTO etapes VALUES (?, ?, ?, ?, NULL)", {qui, nom, numero, appel});
        json resultat = appeler(etape, std::format("{}/{}/{}", encoder(qui), encoder(nom), numero));
        base.changer("UPDATE etapes SET resultat = ? WHERE utilisateur = ? AND mission = ? AND numero = ?", {resultat.dump(), qui, nom, numero});
        ++executees;
        resultats.push_back(std::move(resultat));
    }
    return {{"resultats", resultats}, {"executees", executees}, {"reprises", reprises}};
}

// ---- Oublier et effacer ----

static json expirer(const Base& base, const json& d) {
    return {{"oublies", base.changer("DELETE FROM messages WHERE jour < ?", {entier(d, "jour") - entier(d, "duree")})}};
}

static json effacer(const Base& base, const json& d) {
    const json qui = texte(d, "utilisateur");
    json effaces = json::object();
    Transaction transaction(base);
    for (const char* table : tables) effaces[table] = base.changer(std::format("DELETE FROM {} WHERE utilisateur = ?", table), {qui});
    transaction.valider();
    return {{"effaces", effaces}, {"complet", base.une("PRAGMA wal_checkpoint(TRUNCATE)")->at("busy") == 0}};
}

static json traiter(const Base& base, const std::string& ligne) {
    static const std::map<std::string, std::function<json(const Base&, const json&)>> operations{
        {"ecrire", ecrire}, {"resumer", resumer}, {"contexte", contexte}, {"retenir", retenir},
        {"rappeler", rappeler}, {"mission", mission}, {"expirer", expirer}, {"effacer", effacer}};
    try {
        const json demande = json::parse(ligne);
        const auto operation = operations.find(texte(demande, "op"));
        return operation == operations.end() ? json{{"erreur", "opération inconnue"}} : operation->second(base, demande);
    } catch (const Refus& refus) {
        return {{"erreur", refus.what()}};
    } catch (const Injoignable& panne) {
        return {{"erreur", panne.what()}};
    } catch (const json::exception&) {
        return {{"erreur", "demande invalide"}};
    }
}

int main(int nombre, char** arguments) {
    if (nombre != 2) {
        std::println(stderr, "Usage : memoire base.sqlite");
        return 2;
    }
    curl_global_init(CURL_GLOBAL_DEFAULT);
    try {
        const Base base(arguments[1]);
        for (std::string ligne; std::getline(std::cin, ligne);) {
            std::println("{}", traiter(base, ligne).dump());
            std::fflush(stdout);
        }
    } catch (const std::exception& erreur) {
        std::println(stderr, "{}", erreur.what());
        return 1;
    }
    curl_global_cleanup();
}
