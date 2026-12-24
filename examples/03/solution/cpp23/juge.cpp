// Juge de déploiement : promouvoir, attendre ou revenir, d'après des mesures lues sur l'entrée standard.
#include <algorithm>
#include <cstdint>
#include <expected>
#include <iostream>
#include <nlohmann/json.hpp>
#include <print>
#include <string>
#include <string_view>

using nlohmann::json;
using large = __int128;   // Un produit de trois mesures peut dépasser 64 bits.

struct Regles { std::int64_t requetes_min, erreurs_max, lenteur_max; };
struct Mesure { std::int64_t requetes, echecs, p95; };
struct Entree { Regles regles; Mesure en_place, candidate; };
struct Verdict { std::string_view decision, raison; int code; };

std::int64_t entier(const json& objet, const char* champ, std::int64_t minimum) {
    const auto& valeur = objet.at(champ);             // at() lève une exception si le champ manque.
    if (!valeur.is_number_integer() || valeur.get<std::int64_t>() < minimum)
        throw std::invalid_argument(std::format("{} : entier supérieur ou égal à {} attendu", champ, minimum));
    return valeur.get<std::int64_t>();
}

Mesure mesure(const json& objet) {
    Mesure m{entier(objet, "requetes", 0), entier(objet, "echecs", 0), entier(objet, "p95_ms", 0)};
    if (m.echecs > m.requetes) throw std::invalid_argument("plus d'échecs que de requêtes");
    return m;
}

// std::expected met l'erreur dans le type : l'appelant ne peut pas l'oublier.
std::expected<Entree, std::string> lire(std::istream& flux) {
    try {
        const auto d = json::parse(flux);
        const auto& r = d.at("regles");
        return Entree{{entier(r, "requetes_min", 1), entier(r, "erreurs_max_pour_mille", 0), entier(r, "lenteur_max_pour_cent", 100)},
                      mesure(d.at("en_place")), mesure(d.at("candidate"))};
    } catch (const std::exception& erreur) {
        return std::unexpected(erreur.what());
    }
}

Verdict juger(const Entree& e) {
    const auto& [regles, en_place, candidate] = e;
    // Ces échecs suffisent déjà à dépasser la limite, même si toutes les requêtes suivantes réussissent.
    if (large{candidate.echecs} * 1000 > large{regles.erreurs_max} * std::max(candidate.requetes, regles.requetes_min))
        return {"revenir", "erreurs", 1};
    if (candidate.requetes < regles.requetes_min) return {"attendre", "echantillon", 3};
    if (en_place.requetes < regles.requetes_min) return {"attendre", "reference", 3};
    if (large{candidate.p95} * 100 > large{regles.lenteur_max} * en_place.p95) return {"revenir", "lenteur", 1};
    return {"promouvoir", "sain", 0};
}

int main() {
    const auto entree = lire(std::cin);
    if (!entree) {
        std::println(stderr, "mesures invalides : {}", entree.error());
        return 2;
    }
    const auto verdict = juger(*entree);
    std::println(R"({{"decision": "{}", "raison": "{}"}})", verdict.decision, verdict.raison);
    return verdict.code;
}
