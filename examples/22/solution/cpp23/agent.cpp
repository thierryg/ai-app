// Un petit agent instrumenté : chaque réponse connaît sa trace et son coût. La télémétrie aide, elle ne gêne jamais.
#include <curl/curl.h>

#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <cstdlib>
#include <format>
#include <fstream>
#include <functional>
#include <iostream>
#include <map>
#include <memory>
#include <nlohmann/json.hpp>
#include <optional>
#include <random>
#include <ranges>
#include <regex>
#include <set>
#include <sstream>
#include <string>
#include <vector>

using json = nlohmann::json;
using Monotone = std::chrono::steady_clock;  // L'horloge murale peut reculer, pas celle-ci.
using Entetes = std::vector<std::string>;

static std::string lire(const char* nom, const std::string& defaut = "") {
    const char* v = std::getenv(nom);
    return v && *v ? v : defaut;
}

static const std::string AGENT = "exploitation";
static const std::string LLM = lire("LLM_BASE_URL"), MODELE = lire("LLM_MODEL", "faux-llm-1"), OUTILS = lire("OUTILS_URL");
static const std::string FOURNISSEUR = lire("LLM_PROVIDER", "local"), SERVICE = lire("OTEL_SERVICE_NAME", "agent"), COLLECTEUR = lire("OTEL_EXPORTER_OTLP_ENDPOINT");
static const bool CONTENU = lire("OTEL_INSTRUMENTATION_GENAI_CAPTURE_CONTENT") == "SPAN_ONLY";  // Toute autre valeur : aucun contenu.
static const double ECHANTILLON = std::stod(lire("ECHANTILLON", "1")), LENT_S = std::stod(lire("LENT_S", "30"));
static const int TOURS = std::stoi(lire("TOURS", "12"));
static const std::size_t FILE_MAX = std::stoul(lire("FILE_MAX", "512"));
static const std::array<double, 3> PRIX = [] {  // Entrée, cache, sortie, par million de jetons.
    std::array<double, 3> prix{};
    std::istringstream texte(lire("PRIX", "0,0,0"));
    std::string p;
    for (std::size_t i = 0; i < 3 && std::getline(texte, p, ','); ++i) prix[i] = std::stod(p);
    return prix;
}();
static const std::vector<double> DUREES = [] {  // Bornes conseillées par OpenTelemetry.
    std::vector<double> d;
    for (int n = 0; n < 14; ++n) d.push_back(0.01 * std::pow(2, n));
    return d;
}();
enum Genre { INTERNE = 1, CLIENT = 3 };

/// Peu de valeurs possibles : la sorte d'échec devient une étiquette de métrique.
struct Echec : std::runtime_error {
    using std::runtime_error::runtime_error;
};

// ---- HTTP ----

using Lecteur = std::function<void(std::string_view)>;

/// Le lecteur est appelé par du code C, qui ne sait pas laisser passer une exception : on la garde, et on la relance après.
struct Reception {
    const Lecteur& lecteur;
    std::exception_ptr probleme;
};

static void poster(const std::string& url, const json* corps, long delai, const Entetes& plus, const Lecteur& lecteur) {
    const std::unique_ptr<CURL, decltype(&curl_easy_cleanup)> client(curl_easy_init(), curl_easy_cleanup);
    curl_slist* brut = curl_slist_append(nullptr, "Content-Type: application/json");
    for (const auto& e : plus) brut = curl_slist_append(brut, e.c_str());
    const std::unique_ptr<curl_slist, decltype(&curl_slist_free_all)> entetes(brut, curl_slist_free_all);
    const std::string envoi = corps ? corps->dump() : "";
    Reception reception{lecteur, nullptr};
    curl_easy_setopt(client.get(), CURLOPT_URL, url.c_str());
    curl_easy_setopt(client.get(), CURLOPT_HTTPHEADER, entetes.get());
    if (corps) curl_easy_setopt(client.get(), CURLOPT_POSTFIELDS, envoi.c_str());
    curl_easy_setopt(client.get(), CURLOPT_TIMEOUT, delai);
    curl_easy_setopt(client.get(), CURLOPT_FAILONERROR, 1L);
    curl_easy_setopt(client.get(), CURLOPT_WRITEDATA, &reception);
    curl_easy_setopt(client.get(), CURLOPT_WRITEFUNCTION, +[](char* octets, std::size_t un, std::size_t n, void* ou) -> std::size_t {
        auto& r = *static_cast<Reception*>(ou);
        try {
            r.lecteur({octets, un * n});
            return un * n;
        } catch (...) {
            r.probleme = std::current_exception();
            return 0;
        }
    });
    const auto issue = curl_easy_perform(client.get());
    if (reception.probleme) std::rethrow_exception(reception.probleme);
    if (issue == CURLE_HTTP_RETURNED_ERROR) {
        long code = 0;
        curl_easy_getinfo(client.get(), CURLINFO_RESPONSE_CODE, &code);
        throw Echec(std::to_string(code));
    }
    if (issue != CURLE_OK) throw Echec(issue == CURLE_OPERATION_TIMEDOUT ? "timeout" : "connexion");
}

static json demander(const std::string& url, const json* corps, const Entetes& plus) {
    std::string recu;
    poster(url, corps, 120, plus, [&](std::string_view s) { recu += s; });
    return json::parse(recu);
}

// ---- Les données, au format OTLP ----

static std::string masquer(const std::string& texte) {
    static const std::regex courriel(R"([A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)+)"), telephone(R"((\+33 ?|0)[1-9]([ .-]?[0-9]{2}){4}(?![0-9]))");
    const std::string sans = std::regex_replace(texte, courriel, "[courriel]");
    // std::regex sait regarder devant, pas derrière. On vérifie le caractère précédent à la main.
    std::string sortie;
    auto depart = sans.cbegin();
    for (std::smatch m; std::regex_search(depart, sans.cend(), m, telephone);) {
        const bool colle = m[0].first != sans.cbegin() && std::isdigit(static_cast<unsigned char>(*std::prev(m[0].first)));
        sortie.append(depart, colle ? std::next(m[0].first) : m[0].first);
        if (!colle) sortie += "[telephone]";
        depart = colle ? std::next(m[0].first) : m[0].second;
    }
    return sortie.append(depart, sans.cend());
}

static json nettoyer(json x) {
    if (x.is_string()) return masquer(x.get<std::string>());
    if (x.is_structured())  // Sans ce test : parcourir un nombre rend ce nombre lui-même, et la fonction s'appelle sans fin.
        for (auto& v : x) v = nettoyer(v);
    return x;
}

static json attributs(const json& paires);

static json valeur(const json& x) {
    if (x.is_boolean()) return {{"boolValue", x}};
    if (x.is_number_integer()) return {{"intValue", x.dump()}};  // Les entiers voyagent en texte : JSON les arrondirait au-delà de 2^53.
    if (x.is_number_float()) return {{"doubleValue", x}};
    if (x.is_string()) return {{"stringValue", x}};
    if (x.is_object()) return {{"kvlistValue", {{"values", attributs(x)}}}};
    if (!x.is_array()) return json::object();
    json valeurs = json::array();
    for (const auto& v : x) valeurs.push_back(valeur(v));
    return {{"arrayValue", {{"values", valeurs}}}};
}

static json attributs(const json& paires) {
    json liste = json::array();
    for (const auto& [k, v] : paires.items()) liste.push_back({{"key", k}, {"value", valeur(v)}});
    return liste;
}

static std::string hasard(int octets) {
    static std::random_device source;  // Sous Linux, le hasard du noyau.
    std::string s;
    for (int i = 0; i < octets; ++i) s += std::format("{:02x}", source() & 0xff);
    return s;
}

static const std::string INSTANCE = hasard(8);  // Deux agents du même nom ne mélangent pas leurs compteurs.

static std::int64_t horloge() { return std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::system_clock::now().time_since_epoch()).count(); }

struct Span {
    std::string nom, trace, parent;
    Genre genre;
    json a;
    std::string id = hasard(8), erreur = {};
    std::int64_t debut = horloge(), fin = 0;
    Monotone::time_point chrono = Monotone::now();

    double ecoule() const { return std::chrono::duration<double>(Monotone::now() - chrono).count(); }
    double finir(const std::string& e) {
        const double duree = ecoule();
        fin = debut + static_cast<std::int64_t>(duree * 1e9);
        if (!e.empty()) a["error.type"] = erreur = e;
        return duree;
    }
    std::string entete() const { return "traceparent: 00-" + trace + "-" + id + "-01"; }
    json otlp() const {
        json o = {{"traceId", trace}, {"spanId", id}, {"name", nom}, {"kind", static_cast<int>(genre)}, {"startTimeUnixNano", std::to_string(debut)},
                  {"endTimeUnixNano", std::to_string(fin)}, {"attributes", attributs(a)}, {"status", json::object()}};
        if (!parent.empty()) o["parentSpanId"] = parent;
        if (!erreur.empty()) o["status"]["code"] = 2;
        return o;
    }
};

struct Histogramme {
    std::vector<std::int64_t> cases = std::vector<std::int64_t>(DUREES.size() + 1);
    double somme = 0;
};

/// Accumule, puis envoie après chaque mission. Un collecteur absent coûte deux secondes au plus, jamais une mission.
class Telemetrie {
    using Cle = std::pair<std::string, json>;  // Le nom de la métrique, et ses étiquettes.
    std::int64_t debut_ = horloge();
    json spans_ = json::array(), journaux_ = json::array();
    std::map<Cle, std::int64_t> jetons_;
    std::map<Cle, double> couts_;
    std::map<Cle, Histogramme> durees_;

    static std::size_t borner(json& liste) {  // Mémoire bornée : on perd les plus anciens, et on le dit.
        const std::size_t trop = liste.size() > FILE_MAX ? liste.size() - FILE_MAX : 0;
        liste.erase(liste.begin(), liste.begin() + static_cast<std::ptrdiff_t>(trop));
        return trop;
    }

    json metriques() const {
        std::map<std::string, json> sorties;
        const json dates = {{"startTimeUnixNano", std::to_string(debut_)}, {"timeUnixNano", std::to_string(horloge())}};
        const auto ajouter = [&](const Cle& cle, const char* unite, const char* genre, json point) {
            point.update(dates);
            point["attributes"] = attributs(cle.second);
            auto& m = sorties[cle.first];
            if (m.is_null()) m = {{"name", cle.first}, {"unit", unite}, {genre, {{"aggregationTemporality", 2}, {"dataPoints", json::array()}}}};
            if (genre == std::string("sum")) m[genre]["isMonotonic"] = true;
            m[genre]["dataPoints"].push_back(std::move(point));
        };
        for (const auto& [cle, total] : jetons_) ajouter(cle, "{token}", "sum", {{"asInt", std::to_string(total)}});
        for (const auto& [cle, total] : couts_) ajouter(cle, "EUR", "sum", {{"asDouble", total}});
        for (const auto& [cle, h] : durees_) {
            std::int64_t n = 0;
            json cases = json::array();
            for (const auto c : h.cases) n += c, cases.push_back(std::to_string(c));
            ajouter(cle, "s", "histogram", {{"count", std::to_string(n)}, {"sum", h.somme}, {"bucketCounts", cases}, {"explicitBounds", DUREES}});
        }
        json liste = json::array();
        for (auto& [nom, m] : sorties) liste.push_back(std::move(m));
        return liste;
    }

public:
    std::size_t perdus = 0;

    void compter(const std::string& nom, std::int64_t quantite, const json& etiquettes) { jetons_[{nom, etiquettes}] += quantite; }
    void depenser(double euros, const json& etiquettes) { couts_[{"cursus.cout", etiquettes}] += euros; }
    void mesurer(const std::string& nom, double secondes, json etiquettes, const std::string& erreur = "") {
        if (!erreur.empty()) etiquettes["error.type"] = erreur;
        auto& h = durees_[{nom, etiquettes}];
        ++h.cases[static_cast<std::size_t>(std::ranges::lower_bound(DUREES, secondes) - DUREES.begin())];  // Une borne appartient à la case de gauche.
        h.somme += secondes;
    }
    void garder(const std::vector<Span>& spans, json journal) {
        for (const auto& s : spans) spans_.push_back(s.otlp());
        journaux_.push_back(std::move(journal));
        borner(journaux_);
        perdus += borner(spans_);
    }
    void envoyer() {
        if (COLLECTEUR.empty()) return;
        const auto remettre = [](const char* chemin, const char* ressource, const char* portee, const char* nom, const json& contenu) {
            const json corps = {{ressource, json::array({{{"resource", {{"attributes", attributs({{"service.name", SERVICE}, {"service.instance.id", INSTANCE}})}}},
                                                         {portee, json::array({{{"scope", {{"name", "cursus.agent"}}}, {nom, contenu}}})}}})}};
            poster(COLLECTEUR + "/v1/" + chemin, &corps, 2, {}, [](std::string_view) {});
        };
        try {
            if (!spans_.empty()) remettre("traces", "resourceSpans", "scopeSpans", "spans", spans_), spans_.clear();
            remettre("metrics", "resourceMetrics", "scopeMetrics", "metrics", metriques());
            if (!journaux_.empty()) remettre("logs", "resourceLogs", "scopeLogs", "logRecords", journaux_), journaux_.clear();
        } catch (const Echec&) {
            // On garde ce qui reste, et on réessaie après la mission suivante.
        }
    }
};

// ---- L'agent, et ses trois sortes de spans ----

struct Fin {
    std::string etat, reponse;
};

class Mission {
    Telemetrie& t_;
    const json& regles_;
    std::string tache_, conversation_, trace_ = hasard(16), racine_;
    std::vector<Span> spans_;
    int tours_ = 0;
    std::int64_t entree_ = 0, sortie_ = 0;
    double cout_ = 0;

    Span& ouvrir(const std::string& nom, Genre genre, const std::string& parent, json a) {
        a["gen_ai.agent.name"] = AGENT;
        if (!conversation_.empty()) a["gen_ai.conversation.id"] = conversation_;
        return spans_.emplace_back(Span{.nom = nom, .trace = trace_, .parent = parent, .genre = genre, .a = std::move(a)});
    }

    json discuter(const json& messages, const json& contrats) {
        const json commun = {{"gen_ai.operation.name", "chat"}, {"gen_ai.provider.name", FOURNISSEUR}, {"gen_ai.request.model", MODELE}};
        json a = commun;
        a["gen_ai.request.stream"] = true;
        static const std::regex adresse(R"((https?)://([^/:]+)(?::(\d+))?.*)");
        if (std::smatch m; std::regex_match(LLM, m, adresse)) {
            a["server.address"] = m[2].str();
            a["server.port"] = m[3].matched ? std::stoi(m[3]) : m[1] == "https" ? 443 : 80;
        }
        Span& span = ouvrir("chat " + MODELE, CLIENT, racine_, a);
        ++tours_;
        std::string fin, contenu, reste, erreur;
        json usage;
        std::vector<json> appels;
        const auto lire_morceau = [&](const json& x) {
            if (!span.a.contains("gen_ai.response.time_to_first_chunk")) {
                const double premier = span.ecoule();
                span.a["gen_ai.response.time_to_first_chunk"] = premier;
                t_.mesurer("gen_ai.client.inference.time_to_first_chunk", premier, commun);
            }
            span.a["gen_ai.response.id"] = x.value("id", "");
            span.a["gen_ai.response.model"] = x.value("model", "");
            if (x.contains("usage") && x["usage"].is_object()) usage = x["usage"];
            for (const auto& choix : x.value("choices", json::array())) {
                if (choix.contains("finish_reason") && choix["finish_reason"].is_string()) fin = choix["finish_reason"];
                const json delta = choix.value("delta", json::object());
                const auto texte = [](const json& o, const char* champ) { return o.contains(champ) && o[champ].is_string() ? o[champ].get<std::string>() : ""; };
                contenu += texte(delta, "content");
                if (!delta.contains("tool_calls") || !delta["tool_calls"].is_array()) continue;
                for (const auto& bout : delta["tool_calls"]) {
                    const auto rang = std::min<std::size_t>(bout.value("index", std::size_t{0}), 63);  // Un modèle ne réserve pas notre mémoire.
                    while (appels.size() <= rang) appels.push_back({{"id", ""}, {"type", "function"}, {"function", {{"name", ""}, {"arguments", ""}}}});
                    const auto prolonger = [&](json& cible, const std::string& suite) { cible = cible.get<std::string>() + suite; };
                    prolonger(appels[rang]["id"], texte(bout, "id"));
                    const json f = bout.value("function", json::object());
                    for (const char* champ : {"name", "arguments"}) prolonger(appels[rang]["function"][champ], texte(f, champ));
                }
            }
        };
        const auto suivre = [&](std::string_view octets) {
            reste += octets;
            for (std::size_t bout; (bout = reste.find('\n')) != std::string::npos; reste.erase(0, bout + 1)) {
                const std::string ligne = reste.substr(0, bout);
                if (ligne.starts_with("data:") && !ligne.contains("[DONE]")) lire_morceau(json::parse(ligne.substr(5)));
            }
        };
        std::exception_ptr probleme;
        try {
            Entetes entetes{span.entete()};
            if (const auto cle = lire("LLM_API_KEY"); !cle.empty()) entetes.push_back("Authorization: Bearer " + cle);
            const json corps = {{"model", MODELE}, {"messages", messages}, {"tools", contrats}, {"temperature", 0}, {"max_tokens", 700}, {"stream", true},
                                {"stream_options", {{"include_usage", true}}}};
            poster(LLM + "/chat/completions", &corps, 120, entetes, suivre);
            if (fin != "stop" && fin != "tool_calls") throw Echec("reponse");
        } catch (const Echec& e) {
            erreur = e.what(), probleme = std::current_exception();
        } catch (const json::exception&) {
            erreur = "reponse", probleme = std::current_exception();
        }
        if (usage.is_object()) {  // Même en panne, les jetons déjà payés sont comptés.
            const std::int64_t entree = usage.value("prompt_tokens", 0), sortie = usage.value("completion_tokens", 0);
            const json details = usage.contains("prompt_tokens_details") && usage["prompt_tokens_details"].is_object() ? usage["prompt_tokens_details"] : json::object();
            const std::int64_t cache = details.value("cached_tokens", 0);
            const double cout = (static_cast<double>(entree - cache) * PRIX[0] + static_cast<double>(cache) * PRIX[1] + static_cast<double>(sortie) * PRIX[2]) / 1e6;
            entree_ += entree, sortie_ += sortie, cout_ += cout;
            span.a.update({{"gen_ai.usage.input_tokens", entree}, {"gen_ai.usage.output_tokens", sortie}, {"cursus.cout", cout}});
            if (cache) span.a["gen_ai.usage.cache_read.input_tokens"] = cache;
            const std::string prefixe = "gen_ai.client.inference.usage.";
            t_.compter(prefixe + "input_tokens", entree, commun);
            t_.compter(prefixe + "cache_read.input_tokens", cache, commun);
            t_.compter(prefixe + "output_tokens", sortie, commun);
            t_.depenser(cout, {{"gen_ai.agent.name", AGENT}, {"gen_ai.request.model", MODELE}});
        }
        if (!fin.empty()) span.a["gen_ai.response.finish_reasons"] = json::array({fin});
        t_.mesurer("gen_ai.client.inference.duration", span.finir(erreur), commun, erreur);
        if (probleme) std::rethrow_exception(probleme);
        json message = {{"role", "assistant"}, {"content", contenu}};
        if (!appels.empty()) message["tool_calls"] = appels;
        return message;
    }

    std::pair<std::string, bool> agir(const json& appel, const std::set<std::string>& connus) {
        std::string nom = appel["function"]["name"], erreur;
        if (!connus.contains(nom)) nom = "inconnu";  // Un nom inventé par le modèle ne crée pas une nouvelle série.
        Span& span = ouvrir("execute_tool " + nom, INTERNE, racine_,
                            {{"gen_ai.operation.name", "execute_tool"}, {"gen_ai.tool.name", nom}, {"gen_ai.tool.type", "function"}, {"gen_ai.tool.call.id", appel["id"]}});
        json resultat;
        std::exception_ptr probleme;
        const json arguments = json::parse(appel["function"]["arguments"].get<std::string>(), nullptr, false);
        if (arguments.is_discarded()) {
            erreur = "arguments", resultat = {{"erreur", "les arguments ne sont pas du JSON"}};
        } else {
            if (CONTENU) span.a["gen_ai.tool.call.arguments"] = nettoyer(arguments);
            try {
                resultat = nom == "inconnu" ? json{{"erreur", "outil inconnu"}} : demander(OUTILS + "/outils/" + nom, &arguments, {span.entete()});
                if (resultat.contains("erreur")) erreur = "outil";
            } catch (const Echec& e) {
                erreur = e.what(), probleme = std::current_exception();
            } catch (const json::exception&) {
                erreur = "reponse", probleme = std::current_exception();
            }
        }
        if (CONTENU && !resultat.is_null()) span.a["gen_ai.tool.call.result"] = nettoyer(resultat);
        t_.mesurer("gen_ai.execute_tool.duration", span.finir(erreur), {{"gen_ai.tool.name", nom}}, erreur);
        if (probleme) std::rethrow_exception(probleme);
        return {resultat.dump(), !erreur.empty()};
    }

    Fin conduire() {
        json contrats = demander(OUTILS + "/outils", nullptr, {spans_[0].entete()});
        std::set<std::string> connus;
        for (auto& c : contrats) c.erase("effet"), connus.insert(c["function"]["name"]);
        contrats.push_back(regles_["terminer"]);
        json messages = json::array({{{"role", "system"}, {"content", regles_["consigne"]}}, {{"role", "user"}, {"content", tache_}}});
        int erreurs = 0, muets = 0;
        while (tours_ < TOURS) {
            const json message = discuter(messages, contrats);
            messages.push_back(message);
            if (!message.contains("tool_calls")) {
                if (++muets == 3) return {"echec", "le modèle ne termine pas la mission"};
                messages.push_back({{"role", "user"}, {"content", "Continue avec un outil, ou appelle « terminer »."}});
                continue;
            }
            for (const auto& appel : message["tool_calls"]) {
                if (appel["function"]["name"] == "terminer") {
                    const json fin = json::parse(appel["function"]["arguments"].get<std::string>());
                    return {fin.at("issue"), fin.at("compte_rendu")};
                }
                const auto [contenu, rate] = agir(appel, connus);
                erreurs = rate ? erreurs + 1 : 0;
                if (erreurs == 3) return {"echec", "3 erreurs d'outil de suite"};
                messages.push_back({{"role", "tool"}, {"tool_call_id", appel["id"]}, {"content", contenu}});
            }
        }
        return {"budget", std::format("{} tours", tours_)};
    }

    void clore(const Fin& f) {
        const bool rate = f.etat == "echec" || f.etat == "budget" || f.etat == "erreur";
        Span& racine = spans_[0];
        const double duree = racine.finir(rate ? f.etat : "");
        json suite = {{"cursus.issue", f.etat}, {"cursus.tours", tours_}, {"cursus.cout", cout_}};
        racine.a.update(suite);
        racine.a.update({{"gen_ai.usage.input_tokens", entree_}, {"gen_ai.usage.output_tokens", sortie_}});
        if (CONTENU) {
            const auto parties = [](const std::string& texte) { return json::array({{{"type", "text"}, {"content", masquer(texte)}}}); };
            racine.a["gen_ai.input.messages"] = json::array({{{"role", "user"}, {"parts", parties(tache_)}}});
            racine.a["gen_ai.output.messages"] = json::array({{{"role", "assistant"}, {"parts", parties(f.reponse)}, {"finish_reason", "stop"}}});
        }
        t_.mesurer("gen_ai.invoke_agent.duration", duree, {{"gen_ai.operation.name", "invoke_agent"}, {"gen_ai.agent.name", AGENT}}, rate ? f.etat : "");
        // Le tri se fait à la fin, quand on sait : les échecs et les lenteurs restent toujours, le reste au tirage.
        const bool gardee = rate || duree >= LENT_S || static_cast<double>(std::stoul(trace_.substr(24), nullptr, 16)) / 4294967296.0 < ECHANTILLON;
        suite["cursus.trace_gardee"] = gardee;
        json journal = {{"timeUnixNano", std::to_string(racine.fin)}, {"severityNumber", rate ? 13 : 9}, {"severityText", rate ? "WARN" : "INFO"},
                        {"traceId", trace_}, {"spanId", racine_}, {"body", {{"stringValue", "mission terminée"}}}, {"attributes", attributs(suite)}};
        t_.garder(gardee ? spans_ : std::vector<Span>{}, std::move(journal));
    }

public:
    Mission(const json& demande, const json& regles, Telemetrie& t) : t_(t), regles_(regles), tache_(demande.at("tache")), conversation_(demande.value("conversation", "")) {
        static const std::regex contexte("00-(?!0{32})([0-9a-f]{32})-(?!0{16})([0-9a-f]{16})-[0-9a-f]{2}");
        std::string parent;
        const std::string recu = demande.value("traceparent", "");
        if (std::smatch m; std::regex_match(recu, m, contexte)) trace_ = m[1], parent = m[2];
        racine_ = ouvrir("invoke_agent " + AGENT, INTERNE, parent, {{"gen_ai.operation.name", "invoke_agent"}, {"gen_ai.request.model", MODELE}}).id;
    }

    json traiter() {
        Fin f;
        try {
            f = conduire();
        } catch (const Echec& e) {
            f = {"erreur", e.what()};
        } catch (const json::exception&) {
            f = {"erreur", "reponse"};
        }
        clore(f);
        return {{"etat", f.etat}, {"reponse", f.reponse}, {"tours", tours_}, {"jetons", entree_ + sortie_}, {"cout", std::round(cout_ * 1e6) / 1e6}, {"trace", trace_}};
    }
};

int main(int argc, char** argv) {
    if (argc < 2) return std::cerr << "usage : agent consignes.json\n", 2;
    curl_global_init(CURL_GLOBAL_DEFAULT);
    const json regles = json::parse(std::ifstream(argv[1]));
    Telemetrie t;
    for (std::string ligne; std::getline(std::cin, ligne);) {
        std::cout << Mission(json::parse(ligne), regles, t).traiter().dump() << std::endl;
        t.envoyer();  // Après la réponse : la personne n'attend pas nos mesures.
    }
    if (t.perdus) std::cerr << json{{"spans_perdus", t.perdus}}.dump() << '\n';
    curl_global_cleanup();
}
