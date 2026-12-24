// Une petite gateway LLM : clés par équipe, quota, budget, repli, coûts. Usage : PORT=8100 ./gateway config.json
#include "http.hpp"

#include <array>
#include <chrono>
#include <clocale>
#include <cmath>
#include <curl/curl.h>
#include <cwctype>
#include <deque>
#include <fstream>
#include <iostream>
#include <memory>
#include <mutex>
#include <nlohmann/json.hpp>
#include <openssl/evp.h>
#include <set>
#include <vector>

using json = nlohmann::ordered_json;
using Horloge = std::chrono::steady_clock;
using namespace std::chrono_literals;

constexpr std::size_t TAILLE_MAX = 1024 * 1024;

/// Une exception porte le refus depuis n'importe quelle profondeur jusqu'à la réponse.
struct Refus : std::runtime_error {
    int code;
    std::string genre;
    std::optional<int> attente;
    Refus(int c, std::string g, const std::string& message, std::optional<int> a = {}) : std::runtime_error(message), code(c), genre(std::move(g)), attente(a) {}
};

struct Facture { long long entree = 0, cache = 0, sortie = 0, cout = 0; };

/// 1 $ par million de jetons = 1 000 nanodollars par jeton. Des entiers : aucune erreur d'arrondi cumulée.
struct Cible {
    std::string nom, url, modele, cle_env;
    long long entree, cache, sortie;
    std::chrono::milliseconds delai;

    explicit Cible(const json& c) : nom(c.at("nom")), url(c.at("url")), modele(c.at("modele")), cle_env(c.value("cle_env", "")), entree(tarif(c, "entree")),
        cache(tarif(c, "cache")), sortie(tarif(c, "sortie")), delai(c.at("delai_ms").get<int>()) {}

    /// Rien si les compteurs sont inutilisables.
    std::optional<Facture> facturer(const json& reponse) const {
        const auto lire = [](const json& objet, const char* nom) -> std::optional<long long> {
            if (!objet.is_object() || !objet.contains(nom) || !objet[nom].is_number_integer() || objet[nom] < 0) return std::nullopt;
            return objet[nom].get<long long>();
        };
        if (!reponse.is_object() || !reponse.contains("usage")) return std::nullopt;
        const auto& usage = reponse["usage"];
        const auto lus = lire(usage, "prompt_tokens"), ecrits = lire(usage, "completion_tokens");
        if (!lus || !ecrits) return std::nullopt;
        const auto en_cache = std::min(*lus, usage.contains("prompt_tokens_details") ? lire(usage["prompt_tokens_details"], "cached_tokens").value_or(0) : 0);
        return Facture{*lus, en_cache, *ecrits, (*lus - en_cache) * entree + en_cache * cache + *ecrits * sortie};
    }

private:
    static long long tarif(const json& c, const char* nom) { return std::llround(c.at(nom).get<double>() * 1000); }
};

struct Compte {
    std::string nom;
    long long budget, depense = 0, reserve = 0, requetes = 0;
    std::size_t par_minute;
    std::set<std::string> modeles;
    std::array<long long, 3> jetons{};
    std::deque<Horloge::time_point> arrivees;
    std::chrono::sys_days jour{};

    Compte(std::string n, const json& c) : nom(std::move(n)), budget(std::llround(c.at("budget_jour").get<double>() * 1e9)), par_minute(c.at("requetes_minute")), modeles(c.at("modeles")) {}

    void nouveau_jour() {
        const auto aujourd_hui = std::chrono::floor<std::chrono::days>(std::chrono::system_clock::now());
        if (aujourd_hui == jour) return;
        jour = aujourd_hui;                              // Les réservations en cours survivent à minuit.
        depense = requetes = 0;
        jetons = {};
    }

    void quota() {
        const auto t = Horloge::now();
        while (!arrivees.empty() && t - arrivees.front() >= 60s) arrivees.pop_front();
        if (arrivees.size() >= par_minute)
            throw Refus(429, "quota", "trop de requêtes pour cette équipe", arrivees.empty() ? 60 : static_cast<int>(std::chrono::ceil<std::chrono::seconds>(60s - (t - arrivees.front())).count()));
        arrivees.push_back(t);
    }

    void reserver(long long montant) {
        nouveau_jour();
        if (depense + reserve + montant > budget) throw Refus(402, "budget", "budget du jour insuffisant pour cette requête");
        reserve += montant;
    }
};

/// Des lettres en minuscules, une par case : « é » occupe deux octets dans une std::string.
std::wstring minuscules(const std::string& texte) {
    std::wstring lettres(texte.size() + 1, L'\0');
    const auto n = std::mbstowcs(lettres.data(), texte.c_str(), lettres.size());
    lettres.resize(n == static_cast<std::size_t>(-1) ? 0 : n);
    std::ranges::transform(lettres, lettres.begin(), [](wchar_t c) { return static_cast<wchar_t>(std::towlower(static_cast<wint_t>(c))); });
    return lettres;
}

class Gateway {
    struct Etat { int echecs = 0; Horloge::time_point repos_jusqu_a{}; };

    const json config;
    std::map<std::string, Compte> equipes;               // Rangées par empreinte de clé.
    std::map<std::string, std::vector<Cible>> modeles;
    std::map<std::string, Etat> etats;
    std::mutex verrou;                                   // Protège les comptes, l'état des cibles et le journal.

    /// Ce que l'on sait d'une demande. Le destructeur solde le compte : aucun chemin de sortie ne peut l'oublier.
    struct Suivi {
        Gateway& gateway;
        Compte* compte = nullptr;
        std::string cible;
        int statut = 0, tentatives = 0;
        long long reserve = 0;
        Facture facture;
        Horloge::time_point debut = Horloge::now();
        bool solde = false;

        explicit Suivi(Gateway& g) : gateway(g) {}
        Suivi(const Suivi&) = delete;
        ~Suivi() { solder(); }

        void solder() {
            if (std::exchange(solde, true)) return;
            const std::scoped_lock garde(gateway.verrou);
            if (compte) {
                compte->reserve -= reserve;
                compte->depense += facture.cout;
                compte->requetes += statut == 200;
                compte->jetons = {compte->jetons[0] + facture.entree, compte->jetons[1] + facture.cache, compte->jetons[2] + facture.sortie};
            }
            // Ni la clé, ni le texte : seulement de quoi expliquer la facture.
            const auto ou_nul = [](const std::string& s) { return s.empty() ? json(nullptr) : json(s); };
            std::cout << json{{"equipe", ou_nul(compte ? compte->nom : "")}, {"cible", ou_nul(cible)}, {"statut", statut}, {"tentatives", tentatives}, {"entree", facture.entree},
                              {"cache", facture.cache}, {"sortie", facture.sortie}, {"cout", facture.cout},
                              {"ms", std::chrono::round<std::chrono::milliseconds>(Horloge::now() - debut).count()}}.dump() << std::endl;
        }
    };

    struct Appel {
        const http::Requete& client;
        const Cible& cible;
        Suivi& suivi;
        const bool flux;
        CURL* curl = nullptr;
        bool commence = false;                           // Des mots sont déjà partis : plus aucun repli n'est possible.
        std::string recu{};                              // Le corps entier, ou la ligne en cours d'un flux.

        bool relayer(std::string_view octets) {
            if (!std::exchange(commence, true)) {         // Le premier octet du fournisseur engage la réponse au client.
                suivi.facture.cout = suivi.reserve;      // Si le compteur manque, la réservation est facturée.
                if (!client.commencer_flux({{"X-Fournisseur", cible.nom}, {"X-Tentatives", std::to_string(suivi.tentatives)}})) return false;
            }
            recu += octets;                              // Un paquet peut couper une ligne en deux : on la recolle.
            for (std::size_t fin; (fin = recu.find('\n')) != std::string::npos; recu.erase(0, fin + 1))
                if (const auto ligne = std::string_view(recu).substr(0, fin); ligne.starts_with("data: {") && ligne.contains("\"usage\""))
                    suivi.facture = cible.facturer(json::parse(ligne.substr(6), nullptr, false)).value_or(suivi.facture);
            return client.prise.envoyer(octets);
        }

        /// noexcept : une exception ne doit pas traverser curl, écrit en C.
        static std::size_t recevoir(char* octets, std::size_t un, std::size_t n, void* contexte) noexcept {
            auto& a = *static_cast<Appel*>(contexte);
            long code = 0;
            curl_easy_getinfo(a.curl, CURLINFO_RESPONSE_CODE, &code);
            if (a.flux && code == 200) return a.relayer({octets, un * n}) ? un * n : 0;    // Client parti : 0 coupe aussi l'appel au modèle.
            if (a.recu.size() + un * n > 16 * TAILLE_MAX) return 0;
            a.recu.append(octets, un * n);
            return un * n;
        }

        /// Le code HTTP, ou 0 si le fournisseur n'a pas répondu correctement.
        long lancer(json& corps) {
            corps["model"] = cible.modele;
            const auto envoi = corps.dump(), url = cible.url + "/chat/completions";
            curl_slist* brut = curl_slist_append(nullptr, "Content-Type: application/json");
            if (!cible.cle_env.empty()) {
                const char* cle = std::getenv(cible.cle_env.c_str());
                brut = curl_slist_append(brut, std::format("Authorization: Bearer {}", cle ? cle : "").c_str());
            }
            const std::unique_ptr<curl_slist, decltype(&curl_slist_free_all)> entetes(brut, curl_slist_free_all);
            const std::unique_ptr<CURL, decltype(&curl_easy_cleanup)> poignee(curl_easy_init(), curl_easy_cleanup);
            const long delai = cible.delai.count();
            curl = poignee.get();
            curl_easy_setopt(curl, CURLOPT_URL, url.c_str());
            curl_easy_setopt(curl, CURLOPT_HTTPHEADER, entetes.get());
            curl_easy_setopt(curl, CURLOPT_POSTFIELDS, envoi.c_str());
            curl_easy_setopt(curl, CURLOPT_NOSIGNAL, 1L);
            curl_easy_setopt(curl, CURLOPT_WRITEFUNCTION, &Appel::recevoir);
            curl_easy_setopt(curl, CURLOPT_WRITEDATA, this);
            curl_easy_setopt(curl, CURLOPT_CONNECTTIMEOUT_MS, delai);
            if (flux) {                                  // Un flux peut durer longtemps : seul le silence est limité, à la seconde près.
                curl_easy_setopt(curl, CURLOPT_LOW_SPEED_LIMIT, 1L);
                curl_easy_setopt(curl, CURLOPT_LOW_SPEED_TIME, (delai + 999) / 1000);
            } else {
                curl_easy_setopt(curl, CURLOPT_TIMEOUT_MS, delai);
            }
            long code = 0;
            if (curl_easy_perform(curl) == CURLE_OK) curl_easy_getinfo(curl, CURLINFO_RESPONSE_CODE, &code);
            return code;
        }
    };

    Compte& identifier(const http::Requete& r) {
        auto cle = r.entete("authorization");
        if (cle.starts_with("Bearer ")) cle.erase(0, 7);
        std::array<unsigned char, EVP_MAX_MD_SIZE> resume;
        EVP_Digest(cle.data(), cle.size(), resume.data(), nullptr, EVP_sha256(), nullptr);    // La configuration ne contient que des empreintes.
        std::string hexa;
        for (int i = 0; i < 32; ++i) hexa += std::format("{:02x}", resume[i]);
        const auto trouve = equipes.find(hexa);
        if (trouve == equipes.end()) throw Refus(401, "cle", "clé absente ou inconnue");
        return trouve->second;
    }

    /// L'alias « auto » devient un alias réel, par une règle lisible.
    std::string choisir(const std::string& demande, const json& corps) const {
        const auto regles = config.value("routage", json::object());
        if (!regles.contains(demande)) return demande;
        const auto& regle = regles[demande];
        const auto contenu = corps["messages"].back().value("content", json(""));
        const auto texte = minuscules(contenu.is_string() ? contenu.get<std::string>() : contenu.dump());
        const bool difficile = texte.size() > regle.at("longueur").get<std::size_t>()
            || std::ranges::any_of(regle.at("mots"), [&](const json& mot) { return texte.contains(minuscules(mot.get<std::string>())); });
        return regle.at(difficile ? "difficile" : "simple");
    }

    const std::vector<Cible>& preparer(const Compte& compte, json& corps) const {
        if (!corps.is_object() || !corps.contains("messages") || !corps["messages"].is_array() || corps["messages"].empty() || !corps["messages"].back().is_object())
            throw Refus(400, "requete", "JSON avec « model » et « messages » attendu");
        const auto demande = corps.value("model", json());
        if (!demande.is_string() || !compte.modeles.contains(demande.get<std::string>())) throw Refus(403, "modele", "modèle non autorisé pour cette équipe");
        if (corps.value("n", json(1)) != 1) throw Refus(400, "requete", "« n » doit valoir 1");    // n = 50 multiplierait la dépense par 50.
        auto voulu = corps.value("max_completion_tokens", json());
        if (voulu.is_null()) voulu = corps.value("max_tokens", json());
        const auto maximum = config.at("sortie_max").get<long long>();
        if (!voulu.is_null() && (!voulu.is_number_integer() || voulu < 1)) throw Refus(400, "requete", "« max_tokens » doit être un entier positif");
        corps.erase("max_completion_tokens");
        corps["max_tokens"] = voulu.is_null() ? maximum : std::min(voulu.get<long long>(), maximum);
        if (corps.value("stream", json(false)) == true) corps["stream_options"] = {{"include_usage", true}};    // Sans lui, un flux n'a pas de prix.
        return modeles.at(choisir(demande, corps));
    }

    void noter(const Cible& cible, bool reussi) {
        const std::scoped_lock garde(verrou);
        auto& e = etats[cible.nom];
        e.echecs = reussi ? 0 : e.echecs + 1;
        if (e.echecs >= config.at("echecs_max").get<int>()) e.repos_jusqu_a = Horloge::now() + std::chrono::milliseconds(config.at("repos_ms").get<int>());
    }

    /// Parcourt les cibles dans l'ordre, et répond au client avec la première qui convient.
    void essayer(const http::Requete& client, const std::vector<Cible>& cibles, json& corps, Suivi& suivi) {
        const bool flux = corps.value("stream", json(false)) == true;
        for (const auto& cible : cibles) {
            {
                const std::scoped_lock garde(verrou);
                if (etats[cible.nom].repos_jusqu_a > Horloge::now()) continue;    // Inutile d'attendre son délai.
            }
            ++suivi.tentatives;
            Appel appel{client, cible, suivi, flux};
            const long code = appel.lancer(corps);
            const auto lu = !flux && code == 200 ? json::parse(appel.recu, nullptr, false) : json();
            const bool bon = flux ? appel.commence : code == 200 && !lu.is_discarded();    // Un 200 illisible est une panne comme une autre.
            const bool fautive = code == 400 || code == 404 || code == 413 || code == 422;    // Elle le serait ailleurs aussi.
            noter(cible, bon || fautive);                // Un 401 est un échec : c'est notre clé, pas celle du client.
            if (!bon && !fautive) continue;
            suivi.cible = cible.nom;
            suivi.statut = bon ? 200 : static_cast<int>(code);
            if (appel.commence) return;
            if (bon) suivi.facture = cible.facturer(lu).value_or(Facture{.entree = 0, .cache = 0, .sortie = 0, .cout = suivi.reserve});
            suivi.solder();                              // Avant de répondre : un client qui demande aussitôt ses coûts doit y voir cette requête.
            client.repondre(suivi.statut, appel.recu, {{"X-Fournisseur", cible.nom}, {"X-Tentatives", std::to_string(suivi.tentatives)}, {"X-Cout", std::to_string(suivi.facture.cout)}});
            return;
        }
        throw Refus(suivi.tentatives ? 502 : 503, "fournisseurs", "aucun modèle disponible", 1);
    }

    void discuter(const http::Requete& r, Suivi& suivi) {
        suivi.compte = &identifier(r);
        if (r.chemin != "/v1/chat/completions") throw Refus(404, "chemin", "chemin inconnu");
        if (!r.corps) throw Refus(413, "taille", "corps absent ou trop grand");
        auto corps = json::parse(*r.corps, nullptr, false);
        const auto& cibles = preparer(*suivi.compte, corps);
        // Au pire : un jeton par octet lu, la sortie maximale, et la cible la plus chère.
        const auto sortie = corps["max_tokens"].get<long long>();
        const auto pire = std::ranges::max(cibles | std::views::transform([&](const Cible& c) { return static_cast<long long>(r.corps->size()) * c.entree + sortie * c.sortie; }));
        {
            const std::scoped_lock garde(verrou);        // Vérifier et réserver d'un seul geste : sinon, dix requêtes verraient le même budget libre.
            suivi.compte->quota();
            suivi.compte->reserver(pire);
            suivi.reserve = pire;
        }
        essayer(r, cibles, corps, suivi);
    }

    void couts(const http::Requete& r) {
        auto& c = identifier(r);
        if (r.chemin != "/couts") throw Refus(404, "chemin", "chemin inconnu");
        json bilan;
        {
            const std::scoped_lock garde(verrou);
            c.nouveau_jour();
            bilan = {{"equipe", c.nom}, {"budget", c.budget}, {"depense", c.depense}, {"reserve", c.reserve}, {"requetes", c.requetes},
                     {"entree", c.jetons[0]}, {"cache", c.jetons[1]}, {"sortie", c.jetons[2]}};
        }
        r.repondre(200, bilan.dump());
    }

public:
    explicit Gateway(json c) : config(std::move(c)) {
        for (const auto& [nom, e] : config.at("equipes").items()) equipes.emplace(e.at("cle_sha256"), Compte(nom, e)).first->second.nouveau_jour();
        for (const auto& [alias, cibles] : config.at("modeles").items())
            for (const auto& cible : cibles) modeles[alias].emplace_back(cible);
    }

    void traiter(const http::Requete& r) {
        const auto refuser = [&](const Refus& x) {
            r.repondre(x.code, json{{"error", {{"type", x.genre}, {"message", x.what()}}}}.dump(), x.attente ? http::Entetes{{"Retry-After", std::to_string(*x.attente)}} : http::Entetes{});
        };
        if (r.methode == "GET" && r.chemin == "/sante") {
            r.repondre(200, R"({"etat": "ok"})");
            return;
        }
        if (r.methode == "GET") {
            try { couts(r); } catch (const Refus& x) { refuser(x); }
            return;
        }
        Suivi suivi(*this);
        try {
            discuter(r, suivi);
        } catch (const Refus& x) {
            suivi.statut = x.code;
            suivi.solder();
            refuser(x);
        }
    }
};

int main(int n, char** a) {
    if (n != 2) {
        std::println(stderr, "Usage : PORT=8100 ./gateway config.json");
        return 1;
    }
    std::setlocale(LC_CTYPE, "C.UTF-8");
    curl_global_init(CURL_GLOBAL_DEFAULT);
    try {
        std::ifstream fichier(a[1]);
        Gateway gateway(json::parse(fichier));
        const char *hote = std::getenv("HOTE"), *port = std::getenv("PORT");
        const int numero = port ? std::stoi(port) : 8100;
        http::servir(hote ? hote : "127.0.0.1", numero, TAILLE_MAX, [&] { std::cout << "gateway prête sur le port " << numero << std::endl; },
                     [&](const http::Requete& r) { gateway.traiter(r); });
    } catch (const std::exception& erreur) {
        std::println(stderr, "configuration illisible : {}", erreur.what());
    }
    return 1;
}
