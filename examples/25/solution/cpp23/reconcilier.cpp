// Un petit opérateur GitOps : lire ce que l'on veut, regarder ce qui est, réduire l'écart. Puis recommencer.
#include <algorithm>
#include <array>
#include <cmath>
#include <csignal>
#include <cstdio>
#include <cstdlib>
#include <curl/curl.h>
#include <expected>
#include <filesystem>
#include <format>
#include <fstream>
#include <iterator>
#include <map>
#include <memory>
#include <nlohmann/json.hpp>
#include <openssl/sha.h>
#include <optional>
#include <print>
#include <ranges>
#include <set>
#include <stdexcept>
#include <string>
#include <string_view>
#include <vector>

using json = nlohmann::json;
using namespace std::string_literals;

namespace {

const std::string ETIQUETTE = "cursus/application", EMPREINTE = "cursus/empreinte", GARDER = "cursus/garder";

struct Sorte { std::string_view nom, version, groupe, pluriel; };
// Dans l'ordre où on les applique. Une sorte est désignée par son rang.
constexpr std::array<Sorte, 3> SORTES{{{"ConfigMap", "v1", "/api/v1", "configmaps"},
                                       {"Service", "v1", "/api/v1", "services"},
                                       {"Deployment", "apps/v1", "/apis/apps/v1", "deployments"}}};
constexpr std::size_t DEPLOYMENT = 2;

struct Invalide : std::runtime_error { using runtime_error::runtime_error; };
struct Reseau : std::runtime_error { using runtime_error::runtime_error; };    // Arrête le tour : une exception.
struct Refus { long code; };                                                   // Ne concerne qu'un objet : une valeur.

/// Descendre dans un objet sans risque : une clé absente, ou d'un autre type, donne « null ».
const json& champ(const json& o, std::string_view cle) {
    static const json RIEN;
    const auto e = o.is_object() ? o.find(cle) : o.end();
    return o.is_object() && e != o.end() ? *e : RIEN;
}
template <typename... Cles> std::string texte(const json& o, const Cles&... cles) {
    const json* ici = &champ(o, "metadata");
    ((ici = &champ(*ici, cles)), ...);
    return ici->is_string() ? ici->get<std::string>() : "";
}
long nombre(const json& o, std::string_view cle, long defaut = 0) {
    const auto& v = champ(o, cle);
    return v.is_number() ? v.get<long>() : defaut;
}

// ---- Le cluster

class Cluster {
    struct Fermer {
        void operator()(CURL* c) const { curl_easy_cleanup(c); }
        void operator()(curl_slist* l) const { curl_slist_free_all(l); }
    };
    std::unique_ptr<CURL, Fermer> curl_{curl_easy_init()};
    std::string base_;

    static std::size_t recevoir(char* octets, std::size_t taille, std::size_t n, void* ou) {
        static_cast<std::string*>(ou)->append(octets, taille * n);
        return taille * n;
    }

    /// Rien (« null ») si l'objet n'existe pas.
    std::expected<json, Refus> appeler(const std::string& methode, const Sorte& s, const std::string& nom, const std::string& question = "",
                                       const json& corps = nullptr, const std::string& genre = "application/json") {
        const auto url = std::format("{}{}/namespaces/{}/{}{}{}{}", base_, s.groupe, espace, s.pluriel, nom.empty() ? "" : "/", nom, question);
        const auto envoi = corps.is_null() ? "" : corps.dump();
        const std::unique_ptr<curl_slist, Fermer> entetes(curl_slist_append(nullptr, ("Content-Type: " + genre).c_str()));
        std::string recu;
        CURL* c = curl_.get();
        curl_easy_reset(c);                                                    // Oublie les réglages, garde la connexion.
        curl_easy_setopt(c, CURLOPT_URL, url.c_str());
        curl_easy_setopt(c, CURLOPT_HTTPHEADER, entetes.get());
        curl_easy_setopt(c, CURLOPT_TIMEOUT, 10L);
        curl_easy_setopt(c, CURLOPT_WRITEFUNCTION, recevoir);
        curl_easy_setopt(c, CURLOPT_WRITEDATA, &recu);
        if (!corps.is_null()) curl_easy_setopt(c, CURLOPT_POSTFIELDS, envoi.c_str());
        curl_easy_setopt(c, CURLOPT_CUSTOMREQUEST, methode.c_str());
        if (const auto e = curl_easy_perform(c); e != CURLE_OK) throw Reseau(curl_easy_strerror(e));
        long code = 0;
        curl_easy_getinfo(c, CURLINFO_RESPONSE_CODE, &code);
        if (code == 404 && methode != "PATCH") return nullptr;
        if (code >= 300) return std::unexpected(Refus{code});
        auto rendu = json::parse(recu, nullptr, false);
        if (rendu.is_discarded()) throw Reseau("réponse illisible");
        return rendu;
    }

public:
    const std::string espace;
    Cluster(std::string base, std::string e) : base_(std::move(base)), espace(std::move(e)) {
        while (base_.ends_with('/')) base_.pop_back();
        if (!curl_) throw std::runtime_error("curl");
    }

    auto lire(const Sorte& s, const std::string& nom) { return appeler("GET", s, nom); }

    std::expected<std::vector<json>, Refus> les_notres(const Sorte& s, const std::string& application) {
        const auto liste = appeler("GET", s, "", "?labelSelector=cursus%2Fapplication%3D" + application);
        if (!liste) return std::unexpected(liste.error());
        std::vector<json> objets;
        if (const auto& o = champ(*liste, "items"); o.is_array()) objets.assign(o.begin(), o.end());
        std::ranges::sort(objets, {}, [](const json& o) { return texte(o, "name"); });
        return objets;
    }

    /// « Server-side apply » : le serveur retient quels champs sont à nous, et retire ceux que nous ne demandons plus.
    auto appliquer(const Sorte& s, const json& o) { return appeler("PATCH", s, texte(o, "name"), "?fieldManager=cursus&force=true", o, "application/apply-patch+yaml"); }

    /// Seulement CET objet : s'il a été recréé entre-temps sous le même nom, son uid a changé.
    auto supprimer(const Sorte& s, const json& o) {
        return appeler("DELETE", s, texte(o, "name"), "", {{"kind", "DeleteOptions"}, {"apiVersion", "v1"}, {"propagationPolicy", "Background"}, {"preconditions", {{"uid", texte(o, "uid")}}}});
    }
};

// ---- Le dossier

using Voulus = std::map<std::pair<std::size_t, std::string>, json>;            // Toujours trié : par sorte, puis par nom.

bool nom_permis(const std::string& nom) {
    return !nom.empty() && nom.size() <= 63 && nom.front() != '-' && nom.back() != '-' && nom.find_first_not_of("abcdefghijklmnopqrstuvwxyz0123456789-") == std::string::npos;
}

std::string resume(const std::string& octets) {
    std::array<unsigned char, SHA256_DIGEST_LENGTH> somme{};
    SHA256(reinterpret_cast<const unsigned char*>(octets.data()), octets.size(), somme.data());
    std::string rendu;
    for (const auto o : somme) rendu += std::format("{:02x}", o);
    return rendu;
}

std::optional<std::pair<Voulus::key_type, json>> lire_objet(const std::string& octets, const std::string& espace, const std::string& application) {
    auto o = json::parse(octets, nullptr, false);
    if (!o.is_object() || !champ(o, "metadata").is_object()) return {};
    const auto s = std::ranges::find_if(SORTES, [&](const Sorte& x) { return champ(o, "kind") == x.nom && champ(o, "apiVersion") == x.version; });
    auto& meta = o["metadata"];
    const auto nom = texte(o, "name");
    if (s == SORTES.end() || !nom_permis(nom) || meta.value("namespace", json(espace)) != espace) return {};
    for (const auto& [genre, cle, valeur] : {std::tuple{"labels", ETIQUETTE, application}, std::tuple{"annotations", EMPREINTE, resume(octets)}}) {
        if (!meta.contains(genre)) meta[genre] = json::object();
        if (!meta[genre].is_object()) return {};
        meta[genre][cle] = valeur;
    }
    return std::pair{std::pair{static_cast<std::size_t>(s - SORTES.begin()), nom}, std::move(o)};
}

/// Tout est lu et vérifié avant le premier geste. Un seul fichier faux, et rien ne bouge.
Voulus lire_dossier(const std::string& dossier, const std::string& espace, const std::string& application) {
    std::set<std::filesystem::path> fichiers;
    for (const auto& e : std::filesystem::directory_iterator(dossier))
        if (e.path().extension() == ".json" && !e.path().filename().string().starts_with('.')) fichiers.insert(e.path());
    Voulus voulus;
    for (const auto& chemin : fichiers) {
        const auto fichier = chemin.filename().string();
        std::ifstream f(chemin, std::ios::binary);
        if (!f) throw Invalide(fichier + " : illisible");
        auto lu = lire_objet({std::istreambuf_iterator<char>(f), {}}, espace, application);
        if (!lu) throw Invalide(fichier + " : objet refusé");
        if (const auto [ici, nouveau] = voulus.insert(std::move(*lu)); !nouveau)
            throw Invalide(std::format("{} : {}/{} est décrit deux fois", fichier, SORTES[ici->first.first].nom, ici->first.second));
    }
    if (voulus.empty()) throw Invalide("dossier vide : je ne supprime pas tout");  // Une copie ratée ressemble à « on ne veut plus rien ».
    return voulus;
}

// ---- La comparaison

/// Tout ce que l'on demande est-il là ? Le serveur ajoute des dizaines de champs : ils ne nous regardent pas.
bool couvre(const json& voulu, const json& reel) {
    if (voulu.is_object()) return reel.is_object() && std::ranges::all_of(voulu.items(), [&](const auto& e) { return couvre(e.value(), champ(reel, e.key())); });
    if (voulu.is_array()) return reel.is_array() && std::ranges::equal(voulu, reel, couvre);
    return voulu == reel;
}

std::string sante(const json& o) {
    const auto &etat = champ(o, "status"), &conditions = champ(etat, "conditions");
    if (conditions.is_array() && std::ranges::any_of(conditions, [](const json& c) { return champ(c, "type") == "Progressing" && champ(c, "status") == "False"; })) return "degrade";
    if (nombre(etat, "observedGeneration") < nombre(champ(o, "metadata"), "generation")) return "en_cours";    // Cet état parle encore de la version d'avant.
    const auto voulues = nombre(champ(o, "spec"), "replicas", 1), a_jour = nombre(etat, "updatedReplicas");
    return a_jour >= voulues && nombre(etat, "availableReplicas") >= voulues && nombre(etat, "replicas") <= a_jour ? "sain" : "en_cours";
}

// ---- Un tour

class Tour {
    Cluster& cluster_;
    const std::string& application_;
    const bool reparer_, elaguer_;
    std::vector<std::pair<std::string, std::string>> actions_;                 // (geste, objet)
    std::set<std::string> santes_;

    void noter(const std::string& geste, const Sorte& s, const std::string& nom) { actions_.emplace_back(geste, std::format("{}/{}", s.nom, nom)); }
    bool a(const std::string& geste) const { return std::ranges::contains(actions_ | std::views::keys, geste); }
    bool bloque() const { return a("refuser") || a("echouer"); }

    std::expected<void, Refus> traiter(std::size_t rang, const std::string& nom, const json& voulu) {
        const auto& s = SORTES[rang];
        auto reel = cluster_.lire(s, nom);
        if (!reel) return std::unexpected(reel.error());
        std::string geste;
        if (reel->is_null()) geste = "creer";
        else if (!texte(*reel, "deletionTimestamp").empty()) { santes_.insert("en_cours"); return {}; }                // Il part. On le recréera au prochain tour.
        else if (texte(*reel, "labels", ETIQUETTE) != application_) { noter("refuser", s, nom); return {}; }           // Quelqu'un d'autre l'a créé.
        else if (texte(*reel, "annotations", EMPREINTE) != texte(voulu, "annotations", EMPREINTE)) geste = "mettre_a_jour";   // Le dossier a changé.
        else if (!couvre(voulu, *reel)) geste = reparer_ ? "reparer" : "signaler";                                     // Le cluster a changé, pas le dossier.
        if (!geste.empty() && geste != "signaler")
            if (reel = cluster_.appliquer(s, voulu); !reel) return std::unexpected(reel.error());
        if (!geste.empty()) noter(geste, s, nom);
        if (rang == DEPLOYMENT) santes_.insert(sante(*reel));
        return {};
    }

    std::expected<void, Refus> retirer(const Voulus& voulus) {
        for (std::size_t rang = SORTES.size(); rang-- > 0;) {
            const auto& s = SORTES[rang];
            const auto objets = cluster_.les_notres(s, application_);
            if (!objets) return std::unexpected(objets.error());
            for (const auto& o : *objets) {
                const auto nom = texte(o, "name");
                if (voulus.contains({rang, nom}) || !texte(o, "deletionTimestamp").empty()) continue;
                if (texte(o, "annotations", GARDER) == "true") noter("garder", s, nom);
                else if (!elaguer_) noter("signaler", s, nom);
                else noter(cluster_.supprimer(s, o) ? "supprimer" : "echouer", s, nom);
            }
        }
        return {};
    }

    json bilan(const std::string& etat, const std::string& sante, const std::string& raison = "") const {
        json b{{"etat", etat}, {"sante", sante}, {"actions", json::array()}};
        for (const auto& [geste, objet] : actions_) b["actions"].push_back({{"geste", geste}, {"objet", objet}});
        if (!raison.empty()) b["raison"] = raison;
        return b;
    }

public:
    Tour(Cluster& c, const std::string& application, bool reparer, bool elaguer) : cluster_(c), application_(application), reparer_(reparer), elaguer_(elaguer) {}

    json faire(const std::string& dossier) try {
        const auto voulus = lire_dossier(dossier, cluster_.espace, application_);
        for (const auto& [cle, voulu] : voulus)
            if (!traiter(cle.first, cle.second, voulu)) noter("echouer", SORTES[cle.first], cle.second);
        if (!bloque())                                                         // On ne retire rien tant que le neuf n'est pas en place.
            if (const auto r = retirer(voulus); !r) return bilan("erreur", "inconnu", std::format("HTTP {}", r.error().code));
        return bilan(bloque() ? "erreur" : a("signaler") ? "ecart" : "synchro", santes_.contains("degrade") ? "degrade" : santes_.contains("en_cours") ? "en_cours" : "sain");
    } catch (const Reseau& e) {
        return bilan("injoignable", "inconnu", e.what());
    } catch (const Invalide& e) {
        return bilan("invalide", "inconnu", e.what());
    } catch (const std::filesystem::filesystem_error& e) {
        return bilan("invalide", "inconnu", e.code().message());
    }
};

std::string exige(const char* nom) {
    const char* v = std::getenv(nom);
    if (!v || !*v) throw std::runtime_error(std::format("{} est obligatoire", nom));
    return v;
}
bool permis(const char* nom) { const char* v = std::getenv(nom); return !v || v != "0"s; }

}  // namespace

int main(int argc, char** argv) try {
    if (argc != 2) throw std::runtime_error("usage : reconcilier DOSSIER");
    sigset_t signaux;                                                          // Bloqués, ils attendent leur tour dans sigtimedwait : aucun n'est perdu.
    sigemptyset(&signaux);
    sigaddset(&signaux, SIGTERM);
    sigaddset(&signaux, SIGINT);
    sigprocmask(SIG_BLOCK, &signaux, nullptr);
    curl_global_init(CURL_GLOBAL_DEFAULT);
    const char* p = std::getenv("PERIODE_S");
    const double periode = p ? std::stod(p) : 0;
    const timespec delai{static_cast<time_t>(periode), static_cast<long>(std::fmod(periode, 1) * 1e9)};
    Cluster cluster(exige("KUBE_URL"), exige("ESPACE"));
    const auto application = exige("APPLICATION");
    for (std::string derniere;;) {
        const auto bilan = Tour(cluster, application, permis("REPARER"), permis("ELAGUER")).faire(argv[1]);
        if (const auto ligne = bilan.dump(-1, ' ', false, json::error_handler_t::replace); ligne != derniere) {      // Un opérateur bavard n'est plus lu.
            std::println("{}", ligne);
            std::fflush(stdout);
            derniere = ligne;
        }
        if (periode <= 0) return std::map<std::string, int>{{"synchro", 0}, {"ecart", 1}, {"erreur", 1}, {"invalide", 2}, {"injoignable", 3}}.at(bilan["etat"]);
        if (sigtimedwait(&signaux, nullptr, &delai) > 0) return 0;
    }
} catch (const std::exception& e) {
    std::println(stderr, "{}", e.what());
    return 4;
}
