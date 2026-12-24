// Le monde où l'agent agit, le registre des décisions, et l'appel HTTP qu'ils partagent avec le modèle.
#pragma once
#include <array>
#include <chrono>
#include <curl/curl.h>
#include <fcntl.h>
#include <filesystem>
#include <format>
#include <fstream>
#include <functional>
#include <map>
#include <memory>
#include <mutex>
#include <nlohmann/json.hpp>
#include <openssl/evp.h>
#include <random>
#include <stdexcept>
#include <stop_token>
#include <string>
#include <unistd.h>
#include <vector>

using json = nlohmann::json;                                     // Clés rangées par ordre alphabétique : un objet s'écrit toujours de la même façon.
using namespace std::chrono_literals;

/// Une raison à montrer, et le code HTTP qui va avec. Toute autre exception est une panne : on n'en dit pas plus à l'extérieur.
struct Refus : std::runtime_error {
    int code;
    Refus(int c, const std::string& raison) : std::runtime_error(raison), code(c) {}
};

inline json champ(const json& objet, const std::string& nom) { return objet.is_object() && objet.contains(nom) ? objet[nom] : json(); }
inline std::string chaine(const json& objet, const std::string& nom) { const auto c = champ(objet, nom); return c.is_string() ? c.get<std::string>() : ""; }

inline std::string hexa(auto debut, int n) {
    std::string h;
    for (int i = 0; i < n; ++i) h += std::format("{:02x}", static_cast<unsigned>(debut[i]));
    return h;
}
inline std::string empreinte(const std::string& texte) {
    std::array<unsigned char, EVP_MAX_MD_SIZE> resume;
    EVP_Digest(texte.data(), texte.size(), resume.data(), nullptr, EVP_sha256(), nullptr);
    return hexa(resume.begin(), 32);
}
inline std::string identifiant() {
    std::random_device hasard;
    return std::format("{:08x}{:08x}{:08x}{:08x}", hasard(), hasard(), hasard(), hasard());
}
inline long long maintenant() { return std::chrono::duration_cast<std::chrono::milliseconds>(std::chrono::system_clock::now().time_since_epoch()).count(); }
inline std::string iso(long long ms) { return std::format("{:%FT%T}Z", std::chrono::sys_time<std::chrono::milliseconds>(std::chrono::milliseconds(ms))); }

/// Un appel HTTP. « recevoir » voit passer chaque morceau et peut tout arrêter en rendant faux ; « arret » coupe depuis un autre fil.
struct Appel_http {
    std::string url;
    const json* corps = nullptr;
    std::vector<std::string> entetes{};
    long secondes = 30;                                          // Le temps total, ou le silence toléré pour un flux.
    bool flux = false;
    std::stop_token arret{};

    long lancer(const std::function<bool(std::string_view)>& recevoir) const {
        const std::unique_ptr<CURL, decltype(&curl_easy_cleanup)> c(curl_easy_init(), curl_easy_cleanup);
        curl_slist* brut = curl_slist_append(nullptr, "Content-Type: application/json");
        for (const auto& e : entetes) brut = curl_slist_append(brut, e.c_str());
        const std::unique_ptr<curl_slist, decltype(&curl_slist_free_all)> liste(brut, curl_slist_free_all);
        const std::string envoi = corps ? corps->dump() : "";
        curl_easy_setopt(c.get(), CURLOPT_URL, url.c_str());
        curl_easy_setopt(c.get(), CURLOPT_HTTPHEADER, liste.get());
        curl_easy_setopt(c.get(), CURLOPT_NOSIGNAL, 1L);
        if (corps) curl_easy_setopt(c.get(), CURLOPT_POSTFIELDS, envoi.c_str());
        if (flux) {
            curl_easy_setopt(c.get(), CURLOPT_CONNECTTIMEOUT, secondes);
            curl_easy_setopt(c.get(), CURLOPT_LOW_SPEED_LIMIT, 1L);
            curl_easy_setopt(c.get(), CURLOPT_LOW_SPEED_TIME, secondes);
        } else {
            curl_easy_setopt(c.get(), CURLOPT_TIMEOUT, secondes);
        }
        curl_easy_setopt(c.get(), CURLOPT_WRITEDATA, &recevoir);
        curl_easy_setopt(c.get(), CURLOPT_WRITEFUNCTION, +[](char* octets, std::size_t un, std::size_t n, void* contexte) noexcept -> std::size_t {
            try {                                                // Une exception ne doit pas traverser curl, écrit en C.
                return (*static_cast<const std::function<bool(std::string_view)>*>(contexte))({octets, un * n}) ? un * n : 0;
            } catch (...) {
                return 0;
            }
        });
        curl_easy_setopt(c.get(), CURLOPT_NOPROGRESS, 0L);       // Appelée au moins une fois par seconde, même dans le silence.
        curl_easy_setopt(c.get(), CURLOPT_XFERINFODATA, &arret);
        curl_easy_setopt(c.get(), CURLOPT_XFERINFOFUNCTION, +[](void* contexte, curl_off_t, curl_off_t, curl_off_t, curl_off_t) noexcept -> int {
            return static_cast<const std::stop_token*>(contexte)->stop_requested();
        });
        if (const auto erreur = curl_easy_perform(c.get()); erreur != CURLE_OK) throw std::runtime_error(curl_easy_strerror(erreur));
        long code = 0;
        curl_easy_getinfo(c.get(), CURLINFO_RESPONSE_CODE, &code);
        return code;
    }

    std::pair<long, json> objet() const {
        std::string recu;
        const long code = lancer([&](std::string_view m) { recu += m; return recu.size() < 1 << 20; });
        return {code, json::parse(recu)};
    }
};

class Monde {
    const std::string base;
public:
    std::map<std::string, bool> effet;                           // Présent : l'outil existe. Vrai : il agit.
    json outils = json::array();

    explicit Monde(std::string b) : base(std::move(b)) {
        const auto contrats = Appel_http{.url = base + "/outils"}.objet().second;
        for (const auto& c : contrats) {
            effet[c.at("function").at("name")] = c.at("effet");
            outils.push_back({{"type", "function"}, {"function", c["function"]}});
        }
    }

    std::pair<long, json> poster(const std::string& chemin, const json& corps, const std::string& cle = "") const {
        Appel_http a{.url = base + chemin, .corps = &corps};
        if (!cle.empty()) a.entetes.push_back("Idempotency-Key: " + cle);
        return a.objet();
    }

    /// Ce qui va se passer, et l'empreinte de ce que la personne aura sous les yeux.
    std::pair<json, std::string> apercu(const std::string& outil, const json& arguments) const {
        const auto [code, vu] = poster("/apercu", {{"outil", outil}, {"arguments", arguments}});
        if (code != 200) throw Refus(422, chaine(vu, "erreur"));
        return {vu, empreinte(json::array({outil, arguments, vu}).dump())};
    }
};

/// Un fichier où l'on ajoute seulement. Chaque ligne contient l'empreinte de la précédente.
class Registre {
    std::mutex verrou;
    std::string precedent = std::string(64, '0');
public:
    const std::filesystem::path chemin;

    explicit Registre(std::filesystem::path c) : chemin(std::move(c)) {
        std::ifstream f(chemin);
        for (std::string ligne; std::getline(f, ligne);) precedent = empreinte(ligne);
    }

    void noter(json faits) {
        const std::scoped_lock garde(verrou);
        faits["le"] = iso(maintenant());
        faits["precedent"] = precedent;
        const auto ligne = faits.dump();
        const int fd = ::open(chemin.c_str(), O_WRONLY | O_APPEND | O_CREAT | O_CLOEXEC, 0600);    // std::ofstream ne sait pas appeler fsync.
        const bool ecrit = fd >= 0 && ::write(fd, (ligne + "\n").data(), ligne.size() + 1) == std::ssize(ligne) + 1 && ::fsync(fd) == 0;
        if (fd >= 0) ::close(fd);
        if (!ecrit) throw std::runtime_error("registre : écriture impossible");    // La décision survit à une coupure, avant toute action.
        precedent = empreinte(ligne);
    }
};
