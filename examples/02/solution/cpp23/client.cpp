// Client résilient : délai, reprise avec attente dispersée, disjoncteur et concurrence limitée (C++23).
#include <curl/curl.h>

#include <algorithm>
#include <array>
#include <atomic>
#include <charconv>
#include <chrono>
#include <cmath>
#include <cstdlib>
#include <format>
#include <memory>
#include <mutex>
#include <nlohmann/json.hpp>
#include <optional>
#include <print>
#include <random>
#include <string>
#include <thread>
#include <utility>
#include <vector>

using namespace std::chrono_literals;
using Horloge = std::chrono::steady_clock;  // Ne recule jamais, contrairement à l'heure du système.
using Duree = std::chrono::duration<double, std::milli>;
constexpr Duree attente_maximale = 5s;

static std::string variable(const char* nom, const char* defaut = "") {
    const char* valeur = std::getenv(nom);
    return valeur && *valeur ? valeur : defaut;
}

static std::optional<int> entier(const std::string& texte) {
    int n = 0;
    const char* fin = texte.data() + texte.size();
    const auto [arret, erreur] = std::from_chars(texte.data(), fin, n);
    return erreur == std::errc{} && arret == fin ? std::optional(n) : std::nullopt;
}

static int reglage(const char* nom, int defaut) { return entier(variable(nom)).value_or(defaut); }

class Disjoncteur {
public:
    Disjoncteur(int seuil, Duree repos) : seuil_(seuil), repos_(repos) {}

    bool autoriser() {
        const std::scoped_lock garde(verrou_);
        if (!ouvert_depuis_) return true;
        if (essai_ || Horloge::now() - *ouvert_depuis_ < repos_) return false;
        return essai_ = true;
    }

    void signaler(bool succes) {
        const std::scoped_lock garde(verrou_);
        if (succes) {
            echecs_ = 0;
            ouvert_depuis_.reset();
        } else if (++echecs_; essai_ || (!ouvert_depuis_ && echecs_ >= seuil_)) {
            ouvert_depuis_ = Horloge::now();
        }
        essai_ = false;
    }

private:
    std::mutex verrou_;
    const int seuil_;
    const Duree repos_;
    int echecs_ = 0;
    bool essai_ = false;
    std::optional<Horloge::time_point> ouvert_depuis_;
};

enum class Resultat { reussie, echouee, refusee };

static bool passagere(long code) { return code == 0 || code == 429 || code >= 500; }

static size_t ignorer(char*, size_t taille, size_t nombre, void*) { return taille * nombre; }

class Client {
public:
    Resultat demander(const std::string& question) {
        for (int essai = 1;; ++essai) {
            if (!disjoncteur_.autoriser()) return Resultat::refusee;
            ++tentatives;
            const auto [code, minimum] = appeler(question);
            disjoncteur_.signaler(!passagere(code));
            if (code == 200) return Resultat::reussie;
            if (!passagere(code) || essai >= essais_) return Resultat::echouee;
            const Duree plein = std::min(attente_ * std::exp2(essai - 1), attente_maximale);
            thread_local std::minstd_rand generateur(std::random_device{}());
            std::this_thread::sleep_for(std::max(minimum, plein * std::uniform_real_distribution(0.5, 1.0)(generateur)));
        }
    }

    std::atomic<int> tentatives = 0;

private:
    // Un seul essai. Le code 0 signifie que le serveur n'a pas répondu.
    std::pair<long, Duree> appeler(const std::string& question) const {
        // Un descripteur par thread : libcurl interdit de partager le même entre deux threads.
        thread_local const std::unique_ptr<CURL, decltype(&curl_easy_cleanup)> client(curl_easy_init(), curl_easy_cleanup);
        curl_slist* liste = curl_slist_append(nullptr, "Content-Type: application/json");
        if (!cle_.empty()) liste = curl_slist_append(liste, std::format("Authorization: Bearer {}", cle_).c_str());
        const std::unique_ptr<curl_slist, decltype(&curl_slist_free_all)> entetes(liste, curl_slist_free_all);
        const nlohmann::json requete = {{"model", modele_}, {"messages", {{{"role", "user"}, {"content", question}}}}};
        const std::string corps = requete.dump();
        curl_easy_setopt(client.get(), CURLOPT_URL, adresse_.c_str());
        curl_easy_setopt(client.get(), CURLOPT_HTTPHEADER, entetes.get());
        curl_easy_setopt(client.get(), CURLOPT_POSTFIELDS, corps.c_str());
        curl_easy_setopt(client.get(), CURLOPT_WRITEFUNCTION, ignorer);
        curl_easy_setopt(client.get(), CURLOPT_TIMEOUT_MS, delai_);
        curl_easy_setopt(client.get(), CURLOPT_NOSIGNAL, 1L);  // Indispensable avec plusieurs threads.
        if (curl_easy_perform(client.get()) != CURLE_OK) return {0, 0ms};
        long code = 0;
        curl_off_t secondes = 0;
        curl_easy_getinfo(client.get(), CURLINFO_RESPONSE_CODE, &code);
        curl_easy_getinfo(client.get(), CURLINFO_RETRY_AFTER, &secondes);
        return {code, std::chrono::seconds(secondes)};
    }

    const std::string adresse_ = variable("LLM_BASE_URL") + "/chat/completions";
    const std::string modele_ = variable("LLM_MODEL", "faux-llm-1");
    const std::string cle_ = variable("LLM_API_KEY");
    const long delai_ = reglage("DELAI_MS", 10000);
    const int essais_ = reglage("ESSAIS", 3);
    const Duree attente_{reglage("ATTENTE_MS", 100)};
    Disjoncteur disjoncteur_{reglage("SEUIL", 5), Duree(reglage("REPOS_MS", 1000))};
};

int main(int argc, char** argv) {
    const int nombre = argc == 2 ? entier(argv[1]).value_or(0) : 0;
    if (variable("LLM_BASE_URL").empty() || nombre < 1) {
        std::println(stderr, "erreur : usage : LLM_BASE_URL=http://hôte/v1 client nombre");
        return 2;
    }
    curl_global_init(CURL_GLOBAL_DEFAULT);
    Client client;
    std::array<std::atomic<int>, 3> bilan{};
    std::atomic<int> suivant = 0;
    const auto debut = Horloge::now();
    const std::chrono::milliseconds intervalle(reglage("INTERVALLE_MS", 0));
    {
        std::vector<std::jthread> ouvriers;  // Un jthread attend sa propre fin à la sortie du bloc.
        for (int i = 0; i < reglage("CONCURRENCE", 4); ++i) {
            ouvriers.emplace_back([&] {
                for (int rang; (rang = suivant++) < nombre;) {
                    std::this_thread::sleep_until(debut + rang * intervalle);
                    ++bilan[std::to_underlying(client.demander(std::format("requête {}", rang + 1)))];
                }
            });
        }
    }
    curl_global_cleanup();
    std::println("reussies={} echouees={} refusees={} tentatives={}", bilan[0].load(), bilan[1].load(),
                 bilan[2].load(), client.tentatives.load());
    return bilan[0] == nombre ? 0 : 1;
}
