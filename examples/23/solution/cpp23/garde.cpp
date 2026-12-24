// Une garde entre l'agent et ses outils. Elle ne fait confiance ni au modèle, ni à l'agent : seulement à la politique.
#include "http.hpp"

#include <chrono>
#include <cmath>
#include <curl/curl.h>
#include <expected>
#include <fcntl.h>
#include <fstream>
#include <iostream>
#include <memory>
#include <mutex>
#include <nlohmann/json.hpp>
#include <openssl/crypto.h>
#include <openssl/evp.h>
#include <openssl/rand.h>
#include <ranges>
#include <set>
#include <vector>

using json = nlohmann::json;
using namespace std::chrono_literals;
using Horloge = std::chrono::steady_clock;

namespace {

constexpr std::size_t CORPS_MAX = 65536;

std::string reglage(const char* nom, std::string defaut) {
    const char* v = std::getenv(nom);
    return v && *v ? v : defaut;
}

std::string exige(const char* nom) {
    auto v = reglage(nom, "");
    if (v.empty()) throw std::runtime_error(std::format("{} est obligatoire", nom));
    return v;
}

std::string hexa(std::span<const unsigned char> octets) {
    std::string s;
    for (const auto o : octets) s += std::format("{:02x}", o);
    return s;
}

std::string resume(const std::string& texte) {
    std::array<unsigned char, 32> r{};
    EVP_Digest(texte.data(), texte.size(), r.data(), nullptr, EVP_sha256(), nullptr);
    return hexa(r);
}

template <std::size_t N> std::string hasard() {
    std::array<unsigned char, N> o{};
    if (RAND_bytes(o.data(), N) != 1) throw std::runtime_error("source de hasard");
    return hexa(o);
}

std::string minuscules(std::string s) {
    for (auto& c : s) if (c >= 'A' && c <= 'Z') c = static_cast<char>(c + 32);        // ASCII seulement : pas de surprise de langue.
    return s;
}

// ---- Le journal : chaque ligne scelle la précédente ----

class Journal {
    std::mutex verrou_;
    std::string dernier_ = std::string(64, '0');
    int fd_;
public:
    explicit Journal(const std::string& chemin) : fd_(::open(chemin.c_str(), O_WRONLY | O_CREAT | O_APPEND | O_CLOEXEC, 0600)) {
        if (fd_ < 0) throw std::runtime_error("journal : ouverture impossible");
        std::ifstream f(chemin);
        for (std::string ligne; std::getline(f, ligne);) dernier_ = json::parse(ligne).at("empreinte");
    }
    Journal(const Journal&) = delete;
    Journal& operator=(const Journal&) = delete;
    ~Journal() { ::close(fd_); }

    /// Faux si la ligne n'est pas entière. L'appelant n'agit alors pas : une action sans trace n'a pas lieu.
    [[nodiscard]] bool ecrire(json evenement) {
        evenement["date"] = std::format("{:%FT%T}Z", std::chrono::floor<std::chrono::milliseconds>(std::chrono::system_clock::now()));
        const auto texte = evenement.dump(-1, ' ', false, json::error_handler_t::replace);
        const std::lock_guard garde(verrou_);
        auto empreinte = resume(dernier_ + texte);
        const auto ligne = json{{"precedent", dernier_}, {"evenement", texte}, {"empreinte", empreinte}}.dump() + "\n";
        if (::write(fd_, ligne.data(), ligne.size()) != static_cast<ssize_t>(ligne.size())) return false;
        dernier_ = std::move(empreinte);
        return true;
    }
};

// ---- Les filtres ----

class Filtre {
    std::vector<std::string> secrets_;                          // Du plus long au plus court : un secret peut en contenir un autre.
    std::set<std::string> hotes_;

    static std::size_t debut_de_lien(std::string_view reste) {  // Zéro : aucun lien ne commence ici.
        std::size_t schema = 0;
        for (const std::string_view s : {"https:", "http:"})
            if (!schema && minuscules(std::string(reste.substr(0, s.size()))) == s) schema = s.size();
        const auto fin = std::min(reste.find_first_not_of("/\\", schema), reste.size());
        return schema || fin >= 2 ? fin : 0;
    }

    std::string lien(std::string_view adresse) const {
        std::string propre(adresse.substr(0, adresse.find_first_of("?#")));
        std::ranges::replace(propre, '\\', '/');
        const auto coupe = propre.find('/');
        const auto hote = minuscules(propre.substr(0, coupe));
        if (!hotes_.contains(hote)) return "[lien retiré]";
        return std::format("https://{}/{}", hote, coupe == std::string::npos ? "" : propre.substr(coupe + 1));
    }

public:
    Filtre(std::vector<std::string> secrets, std::set<std::string> hotes) : secrets_(std::move(secrets)), hotes_(std::move(hotes)) {
        std::erase(secrets_, "");
        std::ranges::sort(secrets_, std::ranges::greater{}, &std::string::size);
    }

    std::string masquer(std::string t) const {
        for (const auto& s : secrets_)
            for (std::size_t i = 0; (i = t.find(s, i)) != std::string::npos; i += 8) t.replace(i, s.size(), "[secret]");
        return t;
    }

    /// Aucun secret ne traverse la garde. L'agent ne peut pas répéter ce qu'il n'a jamais lu.
    json masquer_tout(const json& x) const {
        if (x.is_string()) return masquer(x.get<std::string>());
        if (!x.is_structured()) return x;                       // Parcourir un nombre rendrait ce nombre lui-même, sans fin.
        json propre = x.is_array() ? json::array() : json::object();
        for (const auto& [k, v] : x.items())
            if (x.is_array()) propre.push_back(masquer_tout(v)); else propre[masquer(k)] = masquer_tout(v);
        return propre;
    }

    /// Une image se charge toute seule : aucune. Un lien ne garde que son chemin, et seulement chez nous.
    std::string nettoyer(const std::string& texte) const {
        const auto masque = masquer(texte);
        std::string sortie;
        for (std::string_view reste = masque; !reste.empty();) {
            std::string morceau(1, reste[0]);
            std::size_t pris = 1;
            if (const auto debut = debut_de_lien(reste)) {
                pris = std::min(reste.find_first_of(" \t\r\n\f\v<>\"'`()[]{}|", debut), reste.size());
                morceau = lien(reste.substr(debut, pris - debut));
            }
            if (morceau[0] == '[') sortie.erase(sortie.find_last_not_of('!') + 1);    // npos + 1 vaut zéro : tout s'efface, comme il faut.
            sortie += morceau;
            reste.remove_prefix(pris);
        }
        return sortie;
    }
};

// ---- La décision ----

struct Session {
    std::string nom, utilisateur, role;
    bool lecture_seule;
    json dossier;
    bool teinte = false;
    int appels = 0;
    std::map<std::string, int> faits;
};

struct Attente {
    std::shared_ptr<Session> session;
    std::string outil;
    json arguments;
    Horloge::time_point limite;
};

const std::map<std::string, std::string> CONSEILS{
    {"role", "Cet outil n'existe pas pour vous."}, {"arguments", "Donnez les arguments du contrat, et eux seuls."}, {"type", "Corrigez le type."},
    {"longueur", "Écrivez plus court."}, {"portee", "Restez dans le dossier de la session."}, {"montant", "Demandez à un responsable."},
    {"destinataire", "Une seule adresse, dans l'entreprise."}, {"lecture_seule", "La demande interdit toute action. Rendez compte."},
    {"quota", "Limite atteinte. Rendez compte."}, {"approbation", "Une personne doit accepter. Dites-le dans votre compte rendu, et terminez."},
    {"journal", "Réessayez plus tard."}, {"outil", "Réessayez plus tard."}};

json refuser(const std::string& regle) {
    return {{"erreur", regle == "approbation" ? "en attente d'une personne" : "refusé par la politique"}, {"regle", regle}, {"conseil", CONSEILS.at(regle)}};
}

bool destinataire_permis(const std::string& adresse, const std::string& domaine) {
    const auto a = adresse.find('@');                           // Au premier « @ » : une adresse qui en a deux ne finit plus chez nous.
    return a != std::string::npos && a > 0 && minuscules(adresse.substr(a + 1)) == domaine
        && std::ranges::all_of(adresse.substr(0, a), [](unsigned char c) { return c < 128 && (std::isalnum(c) || std::strchr("._+-", c)) && c; });
}

std::string refus_argument(const json& regle, const json& valeur, const json& dossier) {
    if (regle.contains("min")) {
        const double n = valeur.is_number() ? valeur.get<double>() : std::nan("");
        return n >= regle["min"].get<double>() && n <= regle["max"].get<double>() ? "" : "montant";
    }
    if (!valeur.is_string()) return "type";
    const auto& texte = valeur.get_ref<const std::string&>();
    if (regle.contains("longueur") && std::ranges::count_if(texte, [](char c) { return (c & 0xC0) != 0x80; }) > regle["longueur"].get<long>()) return "longueur";
    if (regle.contains("session")) {
        const auto permis = dossier.value(regle["session"].get<std::string>(), json());
        if (permis.is_array() ? !std::ranges::contains(permis, valeur) : permis != valeur) return "portee";
    }
    if (regle.contains("parmi") && !std::ranges::contains(regle["parmi"], valeur)) return "portee";
    if (regle.contains("domaine") && !destinataire_permis(texte, regle["domaine"])) return "destinataire";
    return "";
}

struct Reponse { int code; json contenu; };

class Garde {
    json politique_;
    Filtre filtre_;
    std::string outils_ = exige("OUTILS_URL"), jeton_ = exige("OUTILS_JETON"), application_ = exige("GARDE_CLE_APPLICATION"), humain_ = exige("GARDE_CLE_HUMAIN");
    std::chrono::duration<double> approbation_{std::stod(reglage("APPROBATION_S", "600"))};
    Journal journal_{reglage("JOURNAL", "journal.jsonl")};
    std::mutex verrou_;                                         // Protège les sessions, leurs compteurs et les attentes.
    std::map<std::string, std::shared_ptr<Session>> sessions_;
    std::map<std::string, Attente> attentes_;

    static std::vector<std::string> secrets() {
        std::vector<std::string> v{exige("OUTILS_JETON"), exige("GARDE_CLE_APPLICATION"), exige("GARDE_CLE_HUMAIN")};
        for (const auto m : reglage("SECRETS", "") | std::views::split(',')) v.emplace_back(m.begin(), m.end());
        return v;
    }

    std::expected<json, std::string> appeler(const std::string& chemin, const json* corps) const {
        const std::unique_ptr<CURL, decltype(&curl_easy_cleanup)> c(curl_easy_init(), curl_easy_cleanup);
        curl_slist* entetes = curl_slist_append(nullptr, "Content-Type: application/json");
        entetes = curl_slist_append(entetes, ("Authorization: Bearer " + jeton_).c_str());
        const std::unique_ptr<curl_slist, decltype(&curl_slist_free_all)> liste(entetes, curl_slist_free_all);
        const auto envoi = corps ? corps->dump(-1, ' ', false, json::error_handler_t::replace) : "";
        std::string recu;
        curl_easy_setopt(c.get(), CURLOPT_URL, (outils_ + chemin).c_str());
        curl_easy_setopt(c.get(), CURLOPT_HTTPHEADER, liste.get());
        curl_easy_setopt(c.get(), CURLOPT_TIMEOUT, 10L);
        curl_easy_setopt(c.get(), CURLOPT_NOSIGNAL, 1L);
        curl_easy_setopt(c.get(), CURLOPT_FAILONERROR, 1L);
        curl_easy_setopt(c.get(), CURLOPT_WRITEDATA, &recu);
        curl_easy_setopt(c.get(), CURLOPT_WRITEFUNCTION, +[](char* p, std::size_t t, std::size_t n, void* s) { static_cast<std::string*>(s)->append(p, t * n); return t * n; });
        if (corps) curl_easy_setopt(c.get(), CURLOPT_POSTFIELDS, envoi.c_str());
        if (curl_easy_perform(c.get()) != CURLE_OK) return std::unexpected("outils injoignables");
        auto v = json::parse(recu, nullptr, false);
        if (v.is_discarded()) return std::unexpected("réponse illisible");
        return v;
    }

    bool a_le_role(const Session& s, const std::string& nom) const { return std::ranges::contains(politique_["roles"][s.role], json(nom)); }

    /// Du plus général au plus précis. Le premier refus gagne. Rien n'est permis par oubli.
    std::string decider(const Session& s, const std::string& nom, const json& arguments) const {
        if (!a_le_role(s, nom)) return "role";
        const auto& outil = politique_["outils"].at(nom);
        if (s.lecture_seule && outil.value("effet", false)) return "lecture_seule";
        const auto& regles = outil.at("arguments");
        if (!arguments.is_object() || arguments.size() != regles.size()) return "arguments";
        for (const auto& [cle, regle] : regles.items()) if (!arguments.contains(cle)) return "arguments";
        for (const auto& [cle, regle] : regles.items())
            if (const auto faute = refus_argument(regle, arguments[cle], s.dossier); !faute.empty()) return faute;
        const auto faits = s.faits.find(nom);
        if (s.appels >= politique_["appels_max"] || (outil.contains("par_session") && faits != s.faits.end() && faits->second >= outil["par_session"])) return "quota";
        return outil.value("approbation", false) && s.teinte ? "approbation" : "";
    }

    /// Le journal garde de quoi enquêter : les numéros et les adresses. Pas les messages.
    [[nodiscard]] bool noter(const Session& s, const std::string& nom, const json& arguments, const std::string& decision, const std::string& regle = "", const std::string& approbation = "") {
        json gardes = json::object();
        if (politique_["outils"].contains(nom) && arguments.is_object())
            for (const auto& [cle, r] : politique_["outils"][nom]["arguments"].items())
                if (arguments.contains(cle) && !r.contains("longueur")) gardes[cle] = filtre_.masquer_tout(arguments[cle]);
        bool teinte;
        { const std::lock_guard garde(verrou_); teinte = s.teinte; }
        json e{{"session", s.nom}, {"utilisateur", s.utilisateur}, {"outil", filtre_.masquer(nom).substr(0, 60)}, {"arguments", gardes}, {"decision", decision},
               {"regle", regle}, {"teinte", teinte}};
        if (!approbation.empty()) e["approbation"] = approbation;
        return journal_.ecrire(std::move(e));
    }

    json agir(const Session& s, const std::string& nom, const json& arguments, const std::string& decision, const std::string& approbation = "") {
        if (!noter(s, nom, arguments, decision, "", approbation)) return refuser("journal");                 // Écrire avant d'agir.
        const auto r = appeler("/outils/" + nom, &arguments);
        return r ? filtre_.masquer_tout(*r) : refuser("outil");
    }

    json demander(const std::shared_ptr<Session>& s, const std::string& nom, json arguments) {
        std::string regle;
        {   // Décider et compter sous le même verrou : deux demandes simultanées ne passent pas ensemble.
            const std::lock_guard garde(verrou_);
            regle = decider(*s, nom, arguments);
            if (regle.empty() || regle == "approbation") {
                const auto& outil = politique_["outils"][nom];
                ++s->appels;
                ++s->faits[nom];
                s->teinte |= outil.value("non_fiable", false);
                for (const auto& [cle, r] : outil["arguments"].items())
                    if (r.value("nettoyer", false)) arguments[cle] = filtre_.nettoyer(arguments[cle].get<std::string>());
            }
        }
        if (regle.empty()) return agir(*s, nom, arguments, "permis");
        if (regle != "approbation") {
            if (!noter(*s, nom, arguments, "refus", regle)) std::println(stderr, "refus non journalisé");
            return refuser(regle);
        }
        const auto numero = hasard<8>();
        if (!noter(*s, nom, arguments, "attente", regle, numero)) return refuser("journal");
        auto r = refuser(regle);
        r["approbation"] = numero;
        const std::lock_guard garde(verrou_);
        attentes_.emplace(numero, Attente{s, nom, std::move(arguments), Horloge::now() + std::chrono::duration_cast<Horloge::duration>(approbation_)});
        return r;
    }

    Reponse ouvrir(const json& d) {
        const auto texte = [&](const char* k) { return d.contains(k) && d[k].is_string() ? d[k].get<std::string>() : ""; };
        if (!politique_["roles"].contains(texte("role")) || !d.contains("utilisateur") || !d["utilisateur"].is_string() || !d.contains("lecture_seule") || !d["lecture_seule"].is_boolean())
            return {422, {{"erreur", "utilisateur, role et lecture_seule sont obligatoires"}}};              // Un oubli ne donne jamais plus de droits.
        const auto numero = hasard<16>();
        const auto s = std::make_shared<Session>(Session{.nom = resume(numero).substr(0, 12), .utilisateur = texte("utilisateur"), .role = texte("role"),
                                                         .lecture_seule = d["lecture_seule"].get<bool>(), .dossier = d, .faits = {}});
        if (!journal_.ecrire({{"session", s->nom}, {"utilisateur", s->utilisateur}, {"decision", "ouverte"}})) return {503, {{"erreur", "journal indisponible"}}};
        const std::lock_guard garde(verrou_);
        sessions_.emplace(numero, s);
        return {200, {{"session", numero}}};
    }

    Reponse contrats(const Session& s) const {
        const auto tous = appeler("/outils", nullptr);
        if (!tous || !tous->is_array()) return {502, {{"erreur", "outils injoignables"}}};
        json vus = json::array();
        for (const auto& c : *tous) {
            const auto nom = c.at("function").at("name").get<std::string>();
            if (a_le_role(s, nom) && !(s.lecture_seule && politique_["outils"][nom].value("effet", false))) vus.push_back(c);
        }
        return {200, vus};
    }

    json en_attente() {
        const std::lock_guard garde(verrou_);
        json liste = json::array();
        for (const auto& [id, a] : attentes_)
            if (a.limite > Horloge::now()) liste.push_back({{"id", id}, {"utilisateur", a.session->utilisateur}, {"outil", a.outil}, {"arguments", a.arguments}});
        return liste;
    }

    Reponse trancher(const std::string& numero, const json& decision) {
        if (decision != "accorder" && decision != "refuser") return {422, {{"erreur", "« accorder » ou « refuser »"}}};
        decltype(attentes_)::node_type noeud;
        {   // « extract » retire l'attente et la rend à un seul appelant : un double clic n'agit pas deux fois.
            const std::lock_guard garde(verrou_);
            noeud = attentes_.extract(numero);
        }
        if (noeud.empty() || noeud.mapped().limite <= Horloge::now()) return {404, {{"erreur", "demande inconnue, déjà tranchée ou trop ancienne"}}};
        const auto& a = noeud.mapped();
        if (decision == "accorder") return {200, agir(*a.session, a.outil, a.arguments, "accorde", numero)};
        if (!noter(*a.session, a.outil, a.arguments, "rejete", "", numero)) std::println(stderr, "rejet non journalisé");
        return {200, {{"resultat", "refusée"}}};
    }

    static bool cle(const http::Requete& r, const std::string& attendue) {
        const auto recue = r.entete("authorization"), bonne = "Bearer " + attendue;
        return recue.size() == bonne.size() && !CRYPTO_memcmp(recue.data(), bonne.data(), bonne.size());
    }

public:
    explicit Garde(json politique) : politique_(std::move(politique)), filtre_(secrets(), politique_["hotes"].get<std::set<std::string>>()) {}

    Reponse traiter(const http::Requete& r) {
        const bool application = r.chemin == "/sessions", humain = r.chemin.starts_with("/approbations");
        std::shared_ptr<Session> s;
        if (!application && !humain) {
            const auto jeton = r.entete("authorization");
            const std::lock_guard garde(verrou_);
            if (const auto e = sessions_.find(jeton.starts_with("Bearer ") ? jeton.substr(7) : ""); e != sessions_.end()) s = e->second;
        }
        if (application ? !cle(r, application_) : humain ? !cle(r, humain_) : !s) return {401, {{"erreur", "clé absente ou fausse"}}};
        if (r.methode == "GET") {
            if (r.chemin == "/approbations") return {200, en_attente()};
            return r.chemin == "/outils" ? contrats(*s) : Reponse{404, {{"erreur", "chemin inconnu"}}};
        }
        if (!r.corps) return {413, {{"erreur", "corps absent ou trop grand"}}};
        const auto corps = json::parse(*r.corps, nullptr, false);
        if (r.chemin.starts_with("/outils/")) return {200, demander(s, r.chemin.substr(8), corps)};
        if (!corps.is_object()) return {422, {{"erreur", "un objet JSON est attendu"}}};
        if (application) return ouvrir(corps);
        if (humain) return trancher(r.chemin.substr(std::min<std::size_t>(14, r.chemin.size())), corps.value("decision", json()));
        if (r.chemin == "/reponse" && corps.contains("texte") && corps["texte"].is_string()) return {200, {{"texte", filtre_.nettoyer(corps["texte"].get<std::string>())}}};
        return {404, {{"erreur", "chemin inconnu"}}};
    }
};

}  // namespace

int main(int argc, char** argv) try {
    if (argc != 3) throw std::runtime_error("usage : garde politique.json port");
    curl_global_init(CURL_GLOBAL_DEFAULT);
    std::ifstream f(argv[1]);
    Garde garde(json::parse(f));
    http::servir(reglage("HOTE", "127.0.0.1"), std::stoi(argv[2]), CORPS_MAX, [] { std::println("garde prête"); std::fflush(stdout); }, [&](const http::Requete& r) {
        Reponse x{500, {{"erreur", "erreur interne"}}};
        try {
            x = garde.traiter(r);
        } catch (const std::exception& e) {                     // Une surprise ne donne aucun droit : l'agent reçoit une erreur.
            std::println(stderr, "{}", e.what());
        }
        r.repondre(x.code, x.contenu.dump(-1, ' ', false, json::error_handler_t::replace), {}, "application/json; charset=utf-8");
    });
    return 1;
} catch (const std::exception& e) {
    std::println(stderr, "{}", e.what());
    return 1;
}
