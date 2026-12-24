// Un serveur HTTP/1.1 minimal : un fil par connexion, une demande par connexion. En production, placez-le derrière un vrai serveur.
#pragma once
#include <algorithm>
#include <arpa/inet.h>
#include <cstring>
#include <format>
#include <functional>
#include <map>
#include <netinet/in.h>
#include <netinet/tcp.h>
#include <optional>
#include <print>
#include <string>
#include <string_view>
#include <sys/socket.h>
#include <sys/time.h>
#include <thread>
#include <unistd.h>
#include <utility>

namespace http {

using Entetes = std::map<std::string, std::string>;

/// Possède un descripteur, et le ferme. Une seule variable le possède à la fois : on le déplace, on ne le copie pas.
class Prise {
    int fd_ = -1;
public:
    explicit Prise(int fd) : fd_(fd) {}
    Prise(Prise&& autre) noexcept : fd_(std::exchange(autre.fd_, -1)) {}
    Prise& operator=(Prise&&) = delete;
    ~Prise() { if (fd_ >= 0) ::close(fd_); }
    int fd() const { return fd_; }

    /// Faux : le client est parti. Sans MSG_NOSIGNAL, son départ tuerait tout le programme.
    bool envoyer(std::string_view octets) const {
        while (!octets.empty()) {
            const auto n = ::send(fd_, octets.data(), octets.size(), MSG_NOSIGNAL);
            if (n <= 0) return false;
            octets.remove_prefix(static_cast<std::size_t>(n));
        }
        return true;
    }
    void delai(int option, int secondes) const {
        const timeval t{secondes, 0};
        ::setsockopt(fd_, SOL_SOCKET, option, &t, sizeof t);
    }
};

struct Requete {
    std::string methode, chemin;
    Entetes entetes;                          // Noms en minuscules : la casse ne compte pas.
    std::optional<std::string> corps;         // Rien : absent, trop grand, ou sans longueur annoncée.
    const Prise& prise;

    std::string entete(const std::string& nom) const {
        const auto e = entetes.find(nom);
        return e == entetes.end() ? "" : e->second;
    }

    bool repondre(int code, std::string_view contenu, const Entetes& autres = {}, std::string_view type = "application/json") const {
        auto debut = std::format("HTTP/1.1 {} {}\r\nContent-Type: {}\r\nContent-Length: {}\r\nConnection: close\r\n", code, raison(code), type, contenu.size());
        for (const auto& [nom, valeur] : autres) debut += std::format("{}: {}\r\n", nom, valeur);
        return prise.envoyer(debut + "\r\n") && prise.envoyer(contenu);
    }

    /// Commence une réponse dont on ne connaît pas la taille : la fermeture de la connexion en marquera la fin.
    bool commencer_flux(const Entetes& autres = {}) const {
        std::string debut = "HTTP/1.1 200 OK\r\nContent-Type: text/event-stream\r\nCache-Control: no-store\r\nConnection: close\r\n";
        for (const auto& [nom, valeur] : autres) debut += std::format("{}: {}\r\n", nom, valeur);
        return prise.envoyer(debut + "\r\n");
    }

private:
    static std::string_view raison(int code) {
        static const std::map<int, std::string_view> RAISONS{{200, "OK"}, {202, "Accepted"}, {304, "Not Modified"}, {400, "Bad Request"}, {401, "Unauthorized"},
            {402, "Payment Required"}, {403, "Forbidden"}, {404, "Not Found"}, {409, "Conflict"}, {410, "Gone"}, {413, "Content Too Large"},
            {422, "Unprocessable Content"}, {429, "Too Many Requests"}, {502, "Bad Gateway"}, {503, "Service Unavailable"}};
        const auto r = RAISONS.find(code);
        return r == RAISONS.end() ? "Unknown" : r->second;
    }
};

inline void connexion(const Prise prise, std::size_t corps_max, const std::function<void(const Requete&)>& traiter) {
    std::string recu, bloc(32768, '\0');
    const auto lire = [&] {
        const auto n = ::recv(prise.fd(), bloc.data(), bloc.size(), 0);
        if (n > 0) recu.append(bloc, 0, static_cast<std::size_t>(n));
        return n > 0;
    };
    std::size_t fin;
    while ((fin = recu.find("\r\n\r\n")) == std::string::npos)
        if (recu.size() > bloc.size() || !lire()) return;
    Requete r{.methode = {}, .chemin = {}, .entetes = {}, .corps = {}, .prise = prise};
    const auto un = recu.find(' '), deux = recu.find(' ', un + 1);
    if (un > fin || deux > fin) return;
    r.methode = recu.substr(0, un);
    r.chemin = recu.substr(un + 1, deux - un - 1);
    for (auto debut = recu.find("\r\n") + 2; debut < fin;) {
        const auto bout = std::min(recu.find("\r\n", debut), fin), deux_points = recu.find(':', debut);
        if (deux_points < bout) {
            auto nom = recu.substr(debut, deux_points - debut);
            std::ranges::transform(nom, nom.begin(), [](unsigned char c) { return static_cast<char>(std::tolower(c)); });
            const auto valeur = recu.find_first_not_of(" \t", deux_points + 1);
            r.entetes[nom] = valeur < bout ? recu.substr(valeur, bout - valeur) : "";
        }
        debut = bout + 2;
    }
    recu.erase(0, fin + 4);
    const auto taille = r.entete("content-length");
    if (!taille.empty() && taille.size() < 10 && std::ranges::all_of(taille, [](unsigned char c) { return std::isdigit(c); }) && std::stoul(taille) <= corps_max) {
        const auto n = std::stoul(taille);
        if (r.entetes.contains("expect")) prise.envoyer("HTTP/1.1 100 Continue\r\n\r\n");
        while (recu.size() < n && lire()) {}
        if (recu.size() >= n) r.corps = recu.substr(0, n);
    }
    traiter(r);
    // Fermer avec des octets non lus ferait perdre la réponse au client : on finit de lire, dans une limite raisonnable.
    ::shutdown(prise.fd(), SHUT_WR);
    prise.delai(SO_RCVTIMEO, 1);
    for (int tours = 0; tours < 256 && ::recv(prise.fd(), bloc.data(), bloc.size(), 0) > 0; ++tours) {}
}

/// Ne rend la main que si le port ne s'ouvre pas.
inline void servir(const std::string& hote, int port, std::size_t corps_max, const std::function<void()>& pret, const std::function<void(const Requete&)>& traiter) {
    const Prise ecoute(::socket(AF_INET, SOCK_STREAM, 0));
    const int oui = 1;
    ::setsockopt(ecoute.fd(), SOL_SOCKET, SO_REUSEADDR, &oui, sizeof oui);
    sockaddr_in a{};
    a.sin_family = AF_INET;
    a.sin_port = htons(static_cast<std::uint16_t>(port));
    if (::inet_pton(AF_INET, hote.c_str(), &a.sin_addr) != 1 || ::bind(ecoute.fd(), reinterpret_cast<sockaddr*>(&a), sizeof a) || ::listen(ecoute.fd(), 128)) {
        std::println(stderr, "port {} : {}", port, std::strerror(errno));
        return;
    }
    pret();
    for (;;) {
        Prise prise(::accept(ecoute.fd(), nullptr, nullptr));
        if (prise.fd() < 0) continue;
        prise.delai(SO_RCVTIMEO, 30);
        prise.delai(SO_SNDTIMEO, 30);
        ::setsockopt(prise.fd(), IPPROTO_TCP, TCP_NODELAY, &oui, sizeof oui);    // Un mot du modèle part tout de suite, sans attendre le suivant.
        std::thread([prise = std::move(prise), corps_max, &traiter]() mutable { connexion(std::move(prise), corps_max, traiter); }).detach();
    }
}

}  // namespace http
