// Banc de mesure d'un serveur de modèles : temps du premier jeton et débit.
#include <algorithm>
#include <atomic>
#include <chrono>
#include <cstdlib>
#include <curl/curl.h>
#include <expected>
#include <iostream>
#include <map>
#include <memory>
#include <nlohmann/json.hpp>
#include <optional>
#include <print>
#include <string>
#include <string_view>
#include <thread>
#include <vector>

using nlohmann::json;
using Horloge = std::chrono::steady_clock;    // Monotone : l'heure du système peut reculer.
using Secondes = std::chrono::duration<double>;

struct Mesure { double ttft_ms, jetons; std::optional<double> debit; };
using Issue = std::expected<Mesure, std::string>;    // Une mesure, ou la raison pour laquelle elle ne compte pas.

struct Flux {
    CURL* client = nullptr;
    std::string attente;                              // Ce qui n'est pas encore une ligne entière.
    std::optional<Horloge::time_point> premier, dernier;
    double jetons = 0;
    bool fini = false, illisible = false;

    void lire(std::string_view ligne) {
        if (!ligne.starts_with("data:")) return;
        ligne.remove_prefix(std::min(ligne.find_first_not_of(' ', 5), ligne.size()));
        if (ligne.starts_with("[DONE]")) { fini = true; return; }
        const auto bloc = json::parse(ligne, nullptr, false);    // false : pas d'exception, elle ne doit pas traverser curl, écrit en C.
        if (!bloc.is_object()) { illisible = true; return; }
        if (const auto usage = bloc.find("usage"); usage != bloc.end() && usage->is_object()) jetons = usage->value("completion_tokens", 0.0);
        for (const auto& choix : bloc.value("choices", json::array())) {
            const auto delta = choix.value("delta", json::object());    // Le premier bloc ne porte souvent que le rôle.
            const auto rempli = [&](const char* nom) { const auto t = delta.find(nom); return t != delta.end() && t->is_string() && !t->get_ref<const std::string&>().empty(); };
            if (!rempli("content") && !rempli("reasoning_content") && !rempli("reasoning")) continue;
            dernier = Horloge::now();
            if (!premier) premier = dernier;
        }
    }

    // Les paquets du réseau n'ont aucun rapport avec les lignes. Rendre 0 arrête la lecture.
    static std::size_t recevoir(char* octets, std::size_t unite, std::size_t nombre, void* contexte) noexcept {
        auto& f = *static_cast<Flux*>(contexte);
        const auto taille = unite * nombre;
        long code = 0;
        curl_easy_getinfo(f.client, CURLINFO_RESPONSE_CODE, &code);
        if (code != 200) return taille;
        f.attente.append(octets, taille);
        for (std::size_t fin; (fin = f.attente.find('\n')) != std::string::npos; f.attente.erase(0, fin + 1)) {
            f.lire(std::string_view(f.attente).substr(0, fin));
            if (f.fini || f.illisible) return 0;
        }
        return taille;
    }
};

Issue mesurer(const std::string& url, const std::string& corps, long delai_ms) {
    const std::unique_ptr<CURL, decltype(&curl_easy_cleanup)> client(curl_easy_init(), curl_easy_cleanup);
    const std::unique_ptr<curl_slist, decltype(&curl_slist_free_all)> entetes(curl_slist_append(nullptr, "Content-Type: application/json"), curl_slist_free_all);
    Flux f;
    f.client = client.get();
    curl_easy_setopt(f.client, CURLOPT_URL, url.c_str());
    curl_easy_setopt(f.client, CURLOPT_POSTFIELDS, corps.c_str());
    curl_easy_setopt(f.client, CURLOPT_HTTPHEADER, entetes.get());
    curl_easy_setopt(f.client, CURLOPT_TIMEOUT_MS, delai_ms);
    curl_easy_setopt(f.client, CURLOPT_NOSIGNAL, 1L);    // Obligatoire avec plusieurs fils.
    curl_easy_setopt(f.client, CURLOPT_WRITEFUNCTION, &Flux::recevoir);
    curl_easy_setopt(f.client, CURLOPT_WRITEDATA, &f);
    const auto debut = Horloge::now();
    const auto issue = curl_easy_perform(f.client);
    long code = 0;
    curl_easy_getinfo(f.client, CURLINFO_RESPONSE_CODE, &code);

    if (issue == CURLE_OPERATION_TIMEDOUT) return std::unexpected("delai");
    if (code && code != 200) return std::unexpected(std::format("http_{}", code));
    if (!f.fini) return std::unexpected("coupure");      // Le flux s'est vidé sans jamais montrer [DONE].
    if (!f.premier || f.jetons <= 0) return std::unexpected("vide");
    const double ecriture = Secondes(*f.dernier - *f.premier).count();
    return Mesure{Secondes(*f.premier - debut).count() * 1000, f.jetons,
                  f.jetons > 1 && ecriture > 0 ? std::optional((f.jetons - 1) / ecriture) : std::nullopt};
}

json resumer(std::vector<double> v) {
    if (v.empty()) return nullptr;
    std::ranges::sort(v);
    return {{"mediane", (v[(v.size() - 1) / 2] + v[v.size() / 2]) / 2}, {"min", v.front()}, {"max", v.back()}};
}

struct Demande {
    std::string url, corps;
    int passages, simultanees, chauffe;
    long delai_ms;
};

Demande lire(std::istream& flux) {
    const auto d = json::parse(flux);
    const auto entier = [&](const char* nom, int minimum) {
        if (!d.at(nom).is_number_integer() || d[nom] < minimum) throw std::invalid_argument(nom);
        return d[nom].get<int>();
    };
    const char* base = std::getenv("LLM_BASE_URL");
    if (!base) throw std::invalid_argument("LLM_BASE_URL");
    std::string racine = base;
    while (racine.ends_with('/')) racine.pop_back();
    const json corps{{"model", d.at("modele").get<std::string>()}, {"max_tokens", entier("max_jetons", 1)}, {"temperature", 0}, {"stream", true},
                     {"stream_options", {{"include_usage", true}}},
                     {"messages", json::array({{{"role", "user"}, {"content", d.at("prompt").get<std::string>()}}})}};
    return {racine + "/chat/completions", corps.dump(), entier("passages", 1), entier("simultanees", 1), entier("chauffe", 0),
            static_cast<long>(d.value("delai_s", 120.0) * 1000)};
}

json banc(const Demande& d) {
    for (int i = 0; i < d.chauffe; ++i) (void)mesurer(d.url, d.corps, d.delai_ms);    // Jamais comptée, même ratée.
    std::vector<Issue> issues(d.passages);
    std::atomic<int> suivant = 0;
    const auto debut = Horloge::now();
    {
        std::vector<std::jthread> clients;               // jthread attend la fin de chaque fil à la sortie du bloc.
        for (int c = 0; c < std::min(d.simultanees, d.passages); ++c)
            clients.emplace_back([&] {
                for (int i; (i = suivant++) < d.passages;) issues[i] = mesurer(d.url, d.corps, d.delai_ms);
            });
    }
    const double duree = Secondes(Horloge::now() - debut).count();
    std::vector<double> ttft, debits;
    std::map<std::string, int> echecs;
    double jetons = 0;
    for (const auto& issue : issues) {
        if (!issue) { ++echecs[issue.error()]; continue; }
        ttft.push_back(issue->ttft_ms);
        jetons += issue->jetons;
        if (issue->debit) debits.push_back(*issue->debit);
    }
    return {{"reussies", ttft.size()}, {"echecs", echecs}, {"ttft_ms", resumer(ttft)}, {"debit", resumer(debits)}, {"debit_total", jetons / duree}};
}

int main() {
    curl_global_init(CURL_GLOBAL_DEFAULT);               // Avant de créer le moindre fil.
    try {
        const auto resultat = banc(lire(std::cin));
        std::println("{}", resultat.dump());
        return resultat["reussies"] > 0 ? 0 : 1;
    } catch (const std::exception& erreur) {
        std::println(stderr, "demande invalide : {}", erreur.what());
        return 2;
    }
}
