/// Le strict nécessaire pour parler au serveur Temporal : le format Protocol Buffers, et un appel gRPC par curl.
/// Temporal ne fournit aucun SDK pour C++. Les numéros de champs viennent de ses fichiers .proto publics.
#pragma once
#include <curl/curl.h>

#include <chrono>
#include <cstdint>
#include <memory>
#include <stdexcept>
#include <string>
#include <string_view>
#include <vector>

namespace proto {

/// Un message en cours d'écriture : une suite de « numéro du champ, valeur ». Un message contenu s'écrit comme un texte.
class Ecrit {
public:
    Ecrit& nombre(int champ, std::uint64_t v) { return entier(std::uint64_t(champ) << 3).entier(v); }
    Ecrit& texte(int champ, std::string_view v) {
        entier(std::uint64_t(champ) << 3 | 2).entier(v.size());
        octets_ += v;
        return *this;
    }
    Ecrit& message(int champ, const Ecrit& m) { return texte(champ, m.octets_); }
    const std::string& octets() const { return octets_; }

private:
    /// Sept bits par octet. Le huitième dit s'il en reste.
    Ecrit& entier(std::uint64_t v) {
        for (; v > 127; v >>= 7) octets_ += char(v | 128);
        octets_ += char(v);
        return *this;
    }
    std::string octets_;
};

/// Un message reçu. On le parcourt à chaque question : c'est lent, et suffisant ici.
class Lu {
public:
    explicit Lu(std::string_view octets) : octets_(octets) {}

    std::vector<std::string_view> tous(int cherche) const {
        std::vector<std::string_view> trouves;
        parcourir([&](int champ, std::uint64_t, std::string_view v) { if (champ == cherche) trouves.push_back(v); });
        return trouves;
    }
    std::string_view texte(int cherche) const {
        auto t = tous(cherche);
        return t.empty() ? std::string_view{} : t.back();
    }
    std::uint64_t nombre(int cherche) const {
        std::uint64_t trouve = 0;
        parcourir([&](int champ, std::uint64_t v, std::string_view) { if (champ == cherche) trouve = v; });
        return trouve;
    }

private:
    static std::uint64_t entier(std::string_view& reste) {
        std::uint64_t v = 0;
        for (int decalage = 0; decalage < 64 && !reste.empty(); decalage += 7) {
            auto o = static_cast<unsigned char>(reste.front());
            reste.remove_prefix(1);
            v |= std::uint64_t(o & 127) << decalage;
            if (o < 128) return v;
        }
        throw std::runtime_error("message illisible");
    }
    template <class F> void parcourir(F&& voir) const {
        for (auto reste = octets_; !reste.empty();) {
            auto tete = entier(reste);
            std::uint64_t nombre = 0, taille = 0;
            switch (tete & 7) {
                case 0: nombre = entier(reste); break;
                case 1: taille = 8; break;
                case 2: taille = entier(reste); break;
                case 5: taille = 4; break;
                default: throw std::runtime_error("message illisible");
            }
            if (taille > reste.size()) throw std::runtime_error("message coupé");
            voir(int(tete >> 3), nombre, reste.substr(0, taille));
            reste.remove_prefix(taille);
        }
    }
    std::string_view octets_;
};

inline Ecrit duree(std::chrono::milliseconds ms) {
    return Ecrit{}.nombre(1, ms.count() / 1000).nombre(2, ms.count() % 1000 * 1'000'000);
}
/// Temporal transporte des octets, avec une étiquette qui dit comment les lire. Tous les SDK emploient celle-ci pour le JSON.
inline Ecrit json(std::string_view texte) {
    auto etiquette = Ecrit{}.texte(1, "encoding").texte(2, "json/plain");
    return Ecrit{}.message(1, Ecrit{}.message(1, etiquette).texte(2, texte));
}
inline std::string_view lire_json(std::string_view valeurs) { return Lu(Lu(valeurs).texte(1)).texte(2); }

struct Fermer {
    void operator()(CURL* c) const { curl_easy_cleanup(c); }
    void operator()(curl_slist* l) const { curl_slist_free_all(l); }
    void operator()(char* t) const { curl_free(t); }
};
/// Rend ce que curl a prêté, quelle que soit la sortie de la fonction.
template <class T> using Pret = std::unique_ptr<T, Fermer>;

/// Une connexion au serveur. Chaque fil a la sienne.
class Canal {
public:
    explicit Canal(std::string adresse) : base_("http://" + adresse + "/temporal.api.workflowservice.v1.WorkflowService/") {}

    /// gRPC est un POST en HTTP/2 : un octet « non compressé », quatre octets de taille, le message. Le résultat est annoncé après le corps.
    std::string appeler(const std::string& methode, const Ecrit& demande) {
        const auto& m = demande.octets();
        std::string envoi(5, '\0'), url = base_ + methode;
        for (int i = 0; i < 4; ++i) envoi[1 + i] = char(m.size() >> (24 - 8 * i));
        envoi += m;
        Reception r;
        CURL* c = curl_.get();
        curl_easy_setopt(c, CURLOPT_URL, url.c_str());
        curl_easy_setopt(c, CURLOPT_HTTP_VERSION, long{CURL_HTTP_VERSION_2_PRIOR_KNOWLEDGE});
        curl_easy_setopt(c, CURLOPT_HTTPHEADER, entetes_.get());
        curl_easy_setopt(c, CURLOPT_POSTFIELDS, envoi.data());
        curl_easy_setopt(c, CURLOPT_POSTFIELDSIZE_LARGE, curl_off_t(envoi.size()));
        curl_easy_setopt(c, CURLOPT_TIMEOUT, 75L);        // Le serveur garde une demande de travail une minute.
        curl_easy_setopt(c, CURLOPT_NOSIGNAL, 1L);
        curl_easy_setopt(c, CURLOPT_WRITEFUNCTION, &corps);
        curl_easy_setopt(c, CURLOPT_WRITEDATA, &r);
        curl_easy_setopt(c, CURLOPT_HEADERFUNCTION, &entete);
        curl_easy_setopt(c, CURLOPT_HEADERDATA, &r);
        if (auto echec = curl_easy_perform(c)) throw std::runtime_error(methode + " : " + curl_easy_strerror(echec));
        if (r.statut != "0") throw std::runtime_error(methode + " : statut gRPC " + r.statut + ", " + r.message);
        return r.corps.size() > 5 ? r.corps.substr(5) : "";
    }

private:
    struct Reception { std::string corps, statut, message; };
    static std::size_t corps(char* o, std::size_t un, std::size_t n, void* r) {
        static_cast<Reception*>(r)->corps.append(o, un * n);
        return un * n;
    }
    static std::size_t entete(char* o, std::size_t un, std::size_t n, void* vers) {
        auto& r = *static_cast<Reception*>(vers);
        std::string_view ligne(o, un * n);
        while (ligne.ends_with('\n') || ligne.ends_with('\r')) ligne.remove_suffix(1);
        if (ligne.starts_with("grpc-status: ")) r.statut = ligne.substr(13);
        if (ligne.starts_with("grpc-message: ")) r.message = ligne.substr(14);
        return un * n;
    }
    /// « grpc-timeout » dit au serveur jusqu'à quand nous attendrons : 70 secondes. Sans lui, il refuse de garder la demande ouverte.
    static curl_slist* preparer() {
        curl_slist* l = nullptr;
        for (auto e : {"Content-Type: application/grpc", "TE: trailers", "grpc-timeout: 70S"}) l = curl_slist_append(l, e);
        return l;
    }

    std::string base_;
    Pret<CURL> curl_{curl_easy_init()};
    Pret<curl_slist> entetes_{preparer()};
};

}  // namespace proto
