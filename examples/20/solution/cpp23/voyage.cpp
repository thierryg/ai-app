/// Le voyage : le workflow, ses activités, et l'ouvrier. Le moteur est dans moteur.hpp.
///
///     voyage                        travaille sur la file « voyages »
///     voyage rejouer histoire.json  vérifie que le code actuel sait relire cette histoire
#include "moteur.hpp"

#include <fstream>
#include <iostream>

using moteur::Contexte, moteur::Echec, moteur::json, moteur::Reprise;
using namespace std::chrono_literals;

static std::string reglage(const char* nom, const std::string& defaut) {
    const char* v = std::getenv(nom);
    return v && *v ? v : defaut;
}

// ---- Le workflow : la suite des décisions. Aucun appel réseau, aucune horloge, aucun hasard. ----

constexpr int SEUIL = 1000, TOURS = 6;
const Reprise MODELE{.delai = 60s};
// Une annulation ne renonce jamais (0 essai : aucune limite) : sinon, il reste une chambre que personne n'occupera.
const Reprise TENACE{.essais = 0, .attente_max = 5min};

struct APreciser : std::runtime_error { using runtime_error::runtime_error; };
struct Choix { std::string train, hotel; int nuits, total; };

/// Le modèle propose. Les prix viennent du catalogue, jamais de sa réponse.
static Choix verifier(const std::string& contenu, const std::map<std::string, int>& prix) try {
    auto debut = contenu.find('{');
    auto choix = json::parse(contenu.substr(debut, contenu.rfind('}') - debut + 1));
    const auto train = choix.at("train").get<std::string>(), hotel = choix.at("hotel").get<std::string>();
    if (!choix.at("nuits").is_number_integer()) throw APreciser("");
    const int nuits = choix["nuits"];
    if (nuits < 1 || nuits > 30) throw APreciser("");
    return {train, hotel, nuits, prix.at(train) + nuits * prix.at(hotel)};
} catch (const std::exception&) {
    throw APreciser("proposition illisible");
}

/// La boucle de l'agent. Chaque appel au modèle et à un outil est une activité : aucun n'est payé deux fois.
static Choix preparer(Contexte& ctx, const std::string& texte) {
    static const std::map<std::string, std::string> OUTILS{{"chercher_trains", "trains"}, {"chercher_hotels", "hotels"}};
    ctx.etape = "l'agent prépare";
    json messages = json::array({{{"role", "user"}, {"content", texte}}});
    std::map<std::string, int> prix;
    for (int tour = 0; tour < TOURS; ++tour) {
        json reponse = ctx.activite("demander_modele", messages, MODELE);
        messages.push_back(reponse);
        if (!reponse.contains("tool_calls") || reponse["tool_calls"].empty())
            return verifier(reponse["content"].is_string() ? reponse["content"].get<std::string>() : "", prix);
        for (const auto& appel : reponse["tool_calls"]) {
            json trouves = json::array();
            const auto& fonction = appel.at("function");
            auto arguments = json::parse(fonction.at("arguments").get<std::string>(), nullptr, false);
            auto outil = OUTILS.find(fonction.at("name"));
            if (outil != OUTILS.end() && arguments.is_object() && arguments.contains("ville"))
                trouves = ctx.activite("chercher", {{"quoi", outil->second}, {"ville", arguments["ville"]}});
            for (const auto& t : trouves) prix[t.at("ref")] = t.at("prix");
            messages.push_back({{"role", "tool"}, {"tool_call_id", appel.at("id")}, {"content", trouves.dump()}});
        }
    }
    throw APreciser("l'agent n'a pas conclu");
}

/// La saga : trois actions, et pour chacune son contraire, noté AVANT d'agir. Rend l'état et le motif.
static std::pair<std::string, std::string> reserver(Contexte& ctx, const Choix& c) {
    ctx.etape = "réserve";
    auto action = [&](const std::string& nom, json corps = nullptr) { return json{{"action", nom}, {"cle", ctx.ident() + "-" + nom}, {"corps", std::move(corps)}}; };
    const std::pair<std::string, json> etapes[] = {
        {"trains", {{"ref", c.train}}}, {"hotels", {{"ref", c.hotel}, {"nuits", c.nuits}}}, {"paiements", {{"montant", c.total}}}};
    std::vector<std::string> a_defaire;
    std::string motif;
    for (const auto& [nom, corps] : etapes) try {
        a_defaire.push_back(nom);
        ctx.activite("faire", action(nom, corps));
    } catch (const Echec& e) {
        motif = nom + " : " + e.what();
        break;
    }
    if (!motif.empty()) {
        ctx.etape = "annule";
        for (; !a_defaire.empty(); a_defaire.pop_back()) ctx.activite("annuler", action(a_defaire.back()), TENACE);
        return {"annulé", motif};
    }
    if (ctx.rustine("prevenir"))                          // Ajouté en version 2. Les voyages commencés avant n'ont pas cette étape.
        ctx.activite("faire", action("messages", {{"texte", "Voyage réservé"}}), TENACE);
    return {"réservé", ""};
}

static json voyage(Contexte& ctx) {
    const json demande = ctx.entree();
    auto rendre = [&](const std::string& etat, const std::string& motif, int total) { return json{{"id", ctx.ident()}, {"etat", etat}, {"motif", motif}, {"total", total}}; };
    Choix choix;
    try {
        choix = preparer(ctx, demande.at("texte"));
    } catch (const APreciser& e) {
        return rendre("à préciser", e.what(), 0);
    }
    if (choix.total >= SEUIL) {
        ctx.etape = "attend l'accord";
        auto decision = ctx.attendre("decider", std::chrono::seconds(demande.value("delai_accord_s", 3 * 24 * 3600)));
        if (!decision) return rendre("expiré", "personne n'a répondu", choix.total);
        if (decision->value("accord", json()) != true) return rendre("refusé", "refus de " + decision->value("par", "inconnu"), choix.total);
    }
    auto [etat, motif] = reserver(ctx, choix);
    return rendre(etat, motif, choix.total);
}

// ---- Les activités : tout ce qui touche au monde. Elles peuvent échouer, attendre, et être relancées. ----

static const std::string AGENCE = reglage("AGENCE", "http://127.0.0.1:8131");
static const char CONSIGNE[] = R"(Tu prépares un déplacement professionnel. Appelle chercher_trains, puis chercher_hotels, pour la ville demandée.
Réponds ensuite avec un seul objet JSON, sans autre texte : {"train": "référence", "hotel": "référence", "nuits": nombre})";

static json appeler(const char* methode, const std::string& url, const json& corps = nullptr, const std::string& cle = "") {
    proto::Pret<CURL> c{curl_easy_init()};
    proto::Pret<curl_slist> entetes{
        curl_slist_append(curl_slist_append(nullptr, "Content-Type: application/json"), ("Idempotency-Key: " + cle).c_str())};
    std::string envoi = corps.dump(), recu;
    curl_easy_setopt(c.get(), CURLOPT_URL, url.c_str());
    curl_easy_setopt(c.get(), CURLOPT_CUSTOMREQUEST, methode);
    curl_easy_setopt(c.get(), CURLOPT_HTTPHEADER, entetes.get());
    if (!corps.is_null()) curl_easy_setopt(c.get(), CURLOPT_POSTFIELDS, envoi.c_str());
    curl_easy_setopt(c.get(), CURLOPT_TIMEOUT, 60L);
    curl_easy_setopt(c.get(), CURLOPT_NOSIGNAL, 1L);
    curl_easy_setopt(c.get(), CURLOPT_WRITEFUNCTION, +[](char* o, std::size_t un, std::size_t n, void* vers) { static_cast<std::string*>(vers)->append(o, un * n); return un * n; });
    curl_easy_setopt(c.get(), CURLOPT_WRITEDATA, &recu);
    if (auto echec = curl_easy_perform(c.get())) throw std::runtime_error(curl_easy_strerror(echec));
    long code = 0;
    curl_easy_getinfo(c.get(), CURLINFO_RESPONSE_CODE, &code);
    // 429 et 5xx passeront peut-être. Le reste donnera toujours la même réponse : inutile de réessayer.
    if (code == 429 || code >= 500) throw std::runtime_error(std::format("code {}", code));
    if (code >= 400) throw moteur::Definitif(std::format("code {}", code));
    return json::parse(recu);
}

static json demander_modele(const json& messages) {
    auto outil = [](const char* nom, const char* aide) {
        json parametres{{"type", "object"}, {"properties", {{"ville", {{"type", "string"}}}}}, {"required", {"ville"}}};
        return json{{"type", "function"}, {"function", {{"name", nom}, {"description", aide}, {"parameters", parametres}}}};
    };
    json tous = json::array({{{"role", "system"}, {"content", CONSIGNE}}});
    tous.insert(tous.end(), messages.begin(), messages.end());
    json corps{{"model", reglage("MODELE", "factice")}, {"messages", tous}, {"temperature", 0},
               {"tools", {outil("chercher_trains", "Trains vers une ville"), outil("chercher_hotels", "Hôtels d'une ville")}}};
    return appeler("POST", reglage("MODELE_URL", AGENCE + "/v1") + "/chat/completions", corps).at("choices").at(0).at("message");
}

static json chercher(const json& r) {
    const auto ville = r.at("ville").get<std::string>();
    proto::Pret<char> sure{curl_easy_escape(nullptr, ville.c_str(), int(ville.size()))};
    return appeler("GET", AGENCE + "/catalogue/" + r.at("quoi").get<std::string>() + "/" + sure.get());
}

static json faire(const json& a) { return appeler("POST", AGENCE + "/" + a.at("action").get<std::string>(), a.at("corps"), a.at("cle")); }

static json annuler(const json& a) { return appeler("DELETE", AGENCE + "/" + a.at("action").get<std::string>() + "/" + a.at("cle").get<std::string>()); }

// ---- L'ouvrier ----

static void rejouer(const char* fichier) {
    std::ifstream f(fichier);
    Contexte ctx(moteur::lire(json::parse(f)), "voyages");
    moteur::derouler(ctx, voyage);
    if (!ctx.nouvelles().empty()) throw moteur::Divergence("le code demande plus que l'histoire");
    std::cout << "histoire relue sans écart\n";
}

int main(int n, char** a) try {
    if (n == 3 && std::string_view(a[1]) == "rejouer") return rejouer(a[2]), 0;
    curl_global_init(CURL_GLOBAL_DEFAULT);
    const moteur::Ouvrier ouvrier(reglage("TEMPORAL_ADDRESS", "127.0.0.1:7233"), "voyages", "Voyage", voyage,
                                  {{"demander_modele", demander_modele}, {"chercher", chercher}, {"faire", faire}, {"annuler", annuler}});
    std::vector<std::jthread> fils;
    for (int i = 0; i < 12; ++i) fils.emplace_back([&, i] { ouvrier.tourner(i < 2); });   // Deux décident, dix agissent.
    std::cout << "prêt" << std::endl;
} catch (const std::exception& e) {
    std::cerr << e.what() << "\n";
    return 1;
}
