// Tokeniseur BPE, tête d'attention et échantillonneur, sans bibliothèque de calcul.
#include <algorithm>
#include <cmath>
#include <iostream>
#include <limits>
#include <map>
#include <nlohmann/json.hpp>
#include <numeric>
#include <stdexcept>
#include <string>
#include <utility>
#include <vector>

using nlohmann::json;
using Paire = std::pair<std::size_t, std::size_t>;
using Jetons = std::vector<std::size_t>;
using Ligne = std::vector<double>;
using Matrice = std::vector<Ligne>;

Jetons octets(const std::string& texte) {
    Jetons ids;
    for (unsigned char o : texte) ids.push_back(o);   // unsigned : sinon « é » donnerait un nombre négatif.
    return ids;
}

Jetons fusionner(const Jetons& ids, Paire paire, std::size_t nouveau) {
    Jetons sortie;
    for (std::size_t i = 0; i < ids.size();) {
        if (i + 1 < ids.size() && Paire{ids[i], ids[i + 1]} == paire) {
            sortie.push_back(nouveau);
            i += 2;
        } else {
            sortie.push_back(ids[i++]);
        }
    }
    return sortie;
}

std::vector<Paire> entrainer(const std::string& texte, std::size_t nombre) {
    auto ids = octets(texte);
    std::vector<Paire> fusions;
    for (std::size_t nouveau = 256; nouveau < 256 + nombre; ++nouveau) {
        std::map<Paire, std::size_t> paires;          // Triée : à égalité, max_element garde la plus petite paire.
        for (std::size_t i = 0; i + 1 < ids.size(); ++i) ++paires[{ids[i], ids[i + 1]}];
        auto meilleure = std::ranges::max_element(paires, {}, [](const auto& p) { return p.second; });
        if (meilleure == paires.end() || meilleure->second < 2) break;
        ids = fusionner(ids, meilleure->first, nouveau);
        fusions.push_back(meilleure->first);
    }
    return fusions;
}

Jetons encoder(const std::string& texte, const std::vector<Paire>& fusions) {
    auto ids = octets(texte);
    for (std::size_t rang = 0; rang < fusions.size(); ++rang) ids = fusionner(ids, fusions[rang], 256 + rang);
    return ids;
}

Jetons decoder(const Jetons& jetons, const std::vector<Paire>& fusions) {
    std::vector<Jetons> table;
    for (std::size_t o = 0; o < 256; ++o) table.push_back({o});
    for (auto [a, b] : fusions) {
        auto suite = table.at(a);                     // at() vérifie l'indice, [] ne le ferait pas.
        const auto& fin = table.at(b);
        suite.insert(suite.end(), fin.begin(), fin.end());
        table.push_back(std::move(suite));
    }
    Jetons sortie;
    for (auto j : jetons) sortie.insert(sortie.end(), table.at(j).begin(), table.at(j).end());
    return sortie;
}

Ligne softmax(Ligne scores) {
    if (scores.empty()) return scores;
    const double haut = std::ranges::max(scores);
    for (auto& s : scores) s = std::exp(s - haut);
    const double somme = std::accumulate(scores.begin(), scores.end(), 0.0);
    for (auto& s : scores) s /= somme;
    return scores;
}

std::pair<Matrice, Matrice> attention(const Matrice& q, const Matrice& k, const Matrice& v, bool masque) {
    const auto d = k.empty() ? 0 : k[0].size();
    const auto largeur = v.empty() ? 0 : v[0].size();
    auto large_de = [](std::size_t n) { return [n](const Ligne& l) { return l.size() == n; }; };
    if (d == 0 || v.size() != k.size() || !std::ranges::all_of(q, large_de(d)) || !std::ranges::all_of(k, large_de(d))
        || !std::ranges::all_of(v, large_de(largeur)))
        throw std::invalid_argument("dimensions incompatibles");
    Matrice poids, sortie;
    for (std::size_t i = 0; i < q.size(); ++i) {
        Ligne scores;
        for (std::size_t j = 0; j < k.size(); ++j)
            scores.push_back(masque && j > i ? -std::numeric_limits<double>::infinity()
                                             : std::inner_product(q[i].begin(), q[i].end(), k[j].begin(), 0.0) / std::sqrt(d));
        poids.push_back(softmax(scores));
        Ligne melange(largeur, 0.0);
        for (std::size_t j = 0; j < v.size(); ++j)
            for (std::size_t c = 0; c < largeur; ++c) melange[c] += poids[i][j] * v[j][c];
        sortie.push_back(melange);
    }
    return {poids, sortie};
}

Ligne distribution(const Ligne& scores, double temperature, std::size_t top_k, double top_p) {
    std::vector<std::size_t> ordre(scores.size());
    std::iota(ordre.begin(), ordre.end(), 0);
    std::ranges::stable_sort(ordre, [&](auto a, auto b) { return scores[a] > scores[b]; });
    if (temperature == 0) {
        ordre.resize(std::min<std::size_t>(ordre.size(), 1));
        temperature = 1;
    }
    if (top_k > 0) ordre.resize(std::min(ordre.size(), top_k));
    Ligne gardes;
    for (auto i : ordre) gardes.push_back(scores[i] / temperature);
    const auto p = softmax(gardes);
    std::size_t garde = 0;
    double total = 0;
    while (garde < p.size() && total < top_p) total += p[garde++];
    Ligne resultat(scores.size(), 0.0);
    for (std::size_t i = 0; i < garde; ++i) resultat[ordre[i]] = p[i] / total;
    return resultat;
}

std::size_t tirer(const Ligne& probabilites, double hasard) {
    double total = 0;
    for (std::size_t i = 0; i < probabilites.size(); ++i)
        if (hasard < (total += probabilites[i])) return i;
    for (std::size_t i = probabilites.size(); i-- > 0;)
        if (probabilites[i] > 0) return i;
    throw std::invalid_argument("aucune probabilité positive");
}

json traiter(const json& d) {
    const auto commande = d.at("commande").get<std::string>();
    auto fusions = [&] { return d.at("fusions").get<std::vector<Paire>>(); };
    if (commande == "entrainer") return {{"fusions", entrainer(d.at("texte"), d.at("nombre"))}};
    if (commande == "encoder") return {{"jetons", encoder(d.at("texte"), fusions())}};
    if (commande == "decoder") return {{"octets", decoder(d.at("jetons"), fusions())}};
    if (commande == "attention") {
        auto [poids, sortie] = attention(d.at("q"), d.at("k"), d.at("v"), d.at("masque"));
        return {{"poids", poids}, {"sortie", sortie}};
    }
    if (commande == "distribution")
        return {{"probabilites", distribution(d.at("scores"), d.at("temperature"), d.at("top_k"), d.at("top_p"))}};
    if (commande == "tirer") return {{"jeton", tirer(d.at("probabilites"), d.at("hasard"))}};
    throw std::invalid_argument("commande inconnue");
}

int main() {
    try {
        std::cout << traiter(json::parse(std::cin)) << '\n';
    } catch (const std::exception& erreur) {
        std::cerr << "entrée invalide : " << erreur.what() << '\n';
        return 1;
    }
}
