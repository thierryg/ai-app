// Moteur de recherche hybride : exacte par le sens, BM25 par les mots, fusion RRF, et Qdrant pour passer à l'échelle.
#include <algorithm>
#include <array>
#include <bit>
#include <cmath>
#include <cstdint>
#include <cstdlib>
#include <curl/curl.h>
#include <expected>
#include <filesystem>
#include <format>
#include <fstream>
#include <iostream>
#include <iterator>
#include <map>
#include <memory>
#include <nlohmann/json.hpp>
#include <numeric>
#include <print>
#include <ranges>
#include <set>
#include <string>
#include <unordered_map>
#include <vector>

using json = nlohmann::json;
using Vecteur = std::vector<double>;
using Notes = std::unordered_map<std::size_t, double>; // fragment : score

constexpr double K1 = 1.2, B = 0.75;
constexpr std::size_t RRF = 60, PROFONDEUR = 20, LOT = 64;

// Une valeur ou le nom d'une erreur : le compilateur avertit si l'on oublie de regarder.
template <class T> using Ou = std::expected<T, std::string>;
using std::unexpected;

// Lettre nue des caractères U+00C0 à U+00FF : la table se répète, majuscules puis minuscules.
std::string lettre_latine(unsigned char c)
{
    static constexpr std::string_view LATIN = "aaaaaa*ceeeeiiii-nooooo--uuuuy--";
    const char l = c == 0xBF ? 'y' : LATIN[c & 0x1F];
    return l == '*' ? "ae" : std::string(1, l == '-' ? ' ' : l);
}

// Minuscules, sans accents, suites de lettres et de chiffres. La même fonction pour le corpus et la question.
std::vector<std::string> mots(std::string_view texte)
{
    std::string plat;
    for (std::size_t i = 0; i < texte.size(); i++) {
        const auto c = static_cast<unsigned char>(texte[i]);
        const auto suivant = i + 1 < texte.size() ? static_cast<unsigned char>(texte[i + 1]) : 0;
        if (c >= 'A' && c <= 'Z') {
            plat += static_cast<char>(c + 32);
        } else if ((c >= 'a' && c <= 'z') || (c >= '0' && c <= '9')) {
            plat += static_cast<char>(c);
        } else if (c == 0xC3 && suivant >= 0x80) {
            plat += lettre_latine(suivant), i++;
        } else if (c == 0xC5 && (suivant == 0x92 || suivant == 0x93)) {
            plat += "oe", i++;
        } else if ((c == 0xCC && suivant >= 0x80) || (c == 0xCD && suivant >= 0x80 && suivant <= 0xAF)) {
            i++; // Accent écrit à part : on le retire sans couper le mot.
        } else {
            plat += ' ';
        }
    }
    return plat | std::views::split(' ') | std::views::filter([](auto m) { return !m.empty(); })
         | std::views::transform([](auto m) { return std::string(m.begin(), m.end()); }) | std::ranges::to<std::vector>();
}

Ou<Vecteur> normaliser(Vecteur v)
{
    const double longueur = std::sqrt(std::inner_product(v.begin(), v.end(), v.begin(), 0.0));
    if (longueur == 0 || !std::isfinite(longueur)) return unexpected("vecteur");
    for (double &x : v) x /= longueur;
    return v;
}

// --- Qdrant, par son API HTTP ---

std::string variable(const char *nom, const char *defaut)
{
    const char *valeur = std::getenv(nom);
    return valeur && *valeur ? valeur : defaut;
}

Ou<json> qdrant(const char *methode, const std::string &suffixe, const json &corps)
{
    const std::unique_ptr<CURL, decltype(&curl_easy_cleanup)> client(curl_easy_init(), curl_easy_cleanup);
    const auto adresse = std::format("{}/collections/{}{}", variable("QDRANT_URL", ""), variable("COLLECTION", "fragments"), suffixe);
    const auto cle = "api-key: " + variable("QDRANT_API_KEY", ""), envoi = corps.dump();
    const std::unique_ptr<curl_slist, decltype(&curl_slist_free_all)> entetes(
        curl_slist_append(curl_slist_append(nullptr, "Content-Type: application/json"), cle.c_str()), curl_slist_free_all);
    std::string recu;
    const auto rappel = +[](char *octets, std::size_t taille, std::size_t n, void *sortie) {
        static_cast<std::string *>(sortie)->append(octets, taille * n);
        return taille * n;
    };
    curl_easy_setopt(client.get(), CURLOPT_URL, adresse.c_str());
    curl_easy_setopt(client.get(), CURLOPT_CUSTOMREQUEST, methode);
    curl_easy_setopt(client.get(), CURLOPT_HTTPHEADER, entetes.get());
    curl_easy_setopt(client.get(), CURLOPT_POSTFIELDS, envoi.c_str());
    curl_easy_setopt(client.get(), CURLOPT_WRITEFUNCTION, rappel);
    curl_easy_setopt(client.get(), CURLOPT_WRITEDATA, &recu);
    curl_easy_setopt(client.get(), CURLOPT_TIMEOUT, 30L);
    const CURLcode retour = curl_easy_perform(client.get());
    long code = 0;
    curl_easy_getinfo(client.get(), CURLINFO_RESPONSE_CODE, &code);
    if (retour == CURLE_OK && code == 409 && std::string_view(methode) == "PUT") return json(); // La collection existe déjà.
    const json reponse = json::parse(recu, nullptr, false);
    if (retour != CURLE_OK || code != 200 || !reponse.is_object()) return unexpected("qdrant");
    return reponse.value("result", json());
}

// Qdrant veut un UUID. On le tire de l'identifiant par un hachage FNV-1a : réindexer remplace, sans jamais ajouter.
std::string numero(const std::string &id)
{
    const auto hacher = [&](std::uint64_t h) {
        for (const unsigned char c : id) h = (h ^ c) * 0x100000001b3;
        return h;
    };
    const auto h = std::format("{:016x}{:016x}", hacher(0xcbf29ce484222325), hacher(0x6c62272e07bb0142));
    return std::format("{}-{}-{}-{}-{}", h.substr(0, 8), h.substr(8, 4), h.substr(12, 4), h.substr(16, 4), h.substr(20));
}

// --- Le moteur ---

class Moteur {
    std::vector<json> fragments;
    std::vector<Vecteur> vecteurs;
    std::vector<double> normes;
    std::unordered_map<std::string, std::map<std::size_t, int>> index; // mot : fragment : occurrences
    std::size_t dimension = 0;

    std::string id(std::size_t i) const { return fragments[i].at("id"); }

    // À score égal, l'identifiant décide : l'ordre ne dépend pas du hasard.
    std::vector<std::pair<std::size_t, double>> classer(const Notes &notes, std::size_t k) const
    {
        std::vector<std::pair<std::size_t, double>> ordre(notes.begin(), notes.end());
        std::ranges::sort(ordre, [&](const auto &a, const auto &b) {
            return a.second != b.second ? a.second > b.second : id(a.first) < id(b.first);
        });
        ordre.resize(std::min(k, ordre.size()));
        return ordre;
    }

    std::vector<bool> permis(const json &filtre) const
    {
        return fragments | std::views::transform([&](const json &f) {
            return std::ranges::all_of(filtre.items(), [&](const auto &c) { return f.value(c.key(), json()) == c.value(); });
        }) | std::ranges::to<std::vector<bool>>();
    }

    Ou<Vecteur> valider(const json &vecteur) const
    {
        if (!vecteur.is_array() || vecteur.size() != dimension || !std::ranges::all_of(vecteur, &json::is_number)) return unexpected("vecteur");
        return normaliser(vecteur.get<Vecteur>());
    }

    Ou<Notes> exacte(const json &vecteur, const std::vector<bool> &permis) const
    {
        return valider(vecteur).transform([&](const Vecteur &q) {
            Notes notes;
            for (std::size_t i = 0; i < fragments.size(); i++)
                if (permis[i]) notes[i] = std::inner_product(q.begin(), q.end(), vecteurs[i].begin(), 0.0);
            return notes;
        });
    }

    Notes bm25(const std::string &question, const std::vector<bool> &permis) const
    {
        Notes notes;
        std::set<std::string> vus;
        const auto n = static_cast<double>(fragments.size());
        for (const auto &mot : mots(question)) {
            const auto presents = index.find(mot);
            if (!vus.insert(mot).second || presents == index.end()) continue;
            const auto p = static_cast<double>(presents->second.size());
            const double rarete = std::log(1 + (n - p + 0.5) / (p + 0.5));
            for (const auto &[i, f] : presents->second)
                if (permis[i]) notes[i] += rarete * f * (K1 + 1) / (f + normes[i]);
        }
        return notes;
    }

    Ou<Notes> hybride(const std::string &question, const json &vecteur, const std::vector<bool> &permis) const
    {
        return exacte(vecteur, permis).transform([&](const Notes &sens) {
            Notes notes;
            for (const Notes &liste : {sens, bm25(question, permis)})
                for (std::size_t rang = 1; const auto &[i, _] : classer(liste, PROFONDEUR)) notes[i] += 1.0 / static_cast<double>(RRF + rang++);
            return notes;
        });
    }

    Ou<json> chercher_qdrant(const json &requete, int k) const
    {
        const auto q = valider(requete.value("vecteur", json()));
        if (!q) return unexpected(q.error());
        json corps = {{"query", *q}, {"limit", k}, {"with_payload", json::array({"id"})}};
        const json filtre = requete.value("filtre", json::object()); // Un nom, sinon la boucle parcourrait un objet déjà détruit.
        for (const auto &[champ, valeur] : filtre.items())
            corps["filter"]["must"].push_back({{"key", champ}, {"match", {{"value", valeur}}}});
        if (requete.contains("ef")) corps["params"]["hnsw_ef"] = requete["ef"];
        const auto recu = qdrant("POST", "/points/query", corps);
        if (!recu) return unexpected(recu.error());
        json resultats = json::array();
        try {
            for (const json &p : recu->at("points")) resultats.push_back({{"id", p.at("payload").at("id")}, {"score", p.at("score")}});
        } catch (const json::exception &) {
            return unexpected("qdrant");
        }
        return resultats;
    }

public:
    explicit Moteur(const std::filesystem::path &dossier)
    {
        std::ifstream corpus(dossier / "corpus.jsonl"), brut(dossier / "corpus.f32", std::ios::binary);
        if (!corpus || !brut) throw std::runtime_error("corpus illisible");
        for (std::string ligne; std::getline(corpus, ligne);) fragments.push_back(json::parse(ligne));
        const std::string octets(std::istreambuf_iterator<char>(brut), {});
        dimension = octets.size() / 4 / fragments.size();
        std::vector<double> tailles;
        for (std::size_t i = 0; i < fragments.size(); i++) {
            Vecteur v(dimension);
            for (std::size_t j = 0; j < dimension; j++) {
                std::array<char, 4> o;
                std::copy_n(octets.data() + 4 * (i * dimension + j), 4, o.begin());
                if constexpr (std::endian::native == std::endian::big) std::ranges::reverse(o);
                v[j] = std::bit_cast<float>(o);
            }
            vecteurs.push_back(normaliser(std::move(v)).value());
            const auto liste = mots(fragments[i].at("titre").get<std::string>() + "\n" + fragments[i].at("texte").get<std::string>());
            for (const auto &mot : liste) index[mot][i]++;
            tailles.push_back(static_cast<double>(liste.size()));
        }
        const double moyenne = std::ranges::fold_left(tailles, 0.0, std::plus()) / static_cast<double>(tailles.size());
        for (const double t : tailles) normes.push_back(K1 * (1 - B + B * t / moyenne));
    }

    Ou<std::size_t> indexer() const
    {
        // L'index du filtre avant les points : le graphe en tient alors compte.
        const auto pret = qdrant("PUT", "", {{"vectors", {{"size", dimension}, {"distance", "Cosine"}}}}).and_then([](const json &) {
            return qdrant("PUT", "/index?wait=true", {{"field_name", "equipe"}, {"field_schema", "keyword"}});
        });
        if (!pret) return unexpected(pret.error());
        for (std::size_t debut = 0; debut < fragments.size(); debut += LOT) {
            json points = json::array();
            for (std::size_t i = debut; i < std::min(debut + LOT, fragments.size()); i++)
                points.push_back({{"id", numero(id(i))}, {"vector", vecteurs[i]}, {"payload", fragments[i]}});
            if (const auto r = qdrant("PUT", "/points?wait=true", {{"points", points}}); !r) return unexpected(r.error());
        }
        return fragments.size();
    }

    Ou<json> repondre(const std::string &ligne) const
    {
        const json requete = json::parse(ligne, nullptr, false);
        if (!requete.is_object()) return unexpected("json");
        const json mode = requete.value("mode", json()), kj = requete.value("k", json(5)), question = requete.value("question", json());
        const json vecteur = requete.value("vecteur", json());
        if (mode != "exacte" && mode != "bm25" && mode != "hybride" && mode != "qdrant") return unexpected("mode");
        if (!kj.is_number_integer() || kj < 1 || kj > 100) return unexpected("k");
        if ((mode == "bm25" || mode == "hybride") && !question.is_string()) return unexpected("question");
        if (mode == "qdrant") return chercher_qdrant(requete, kj);
        const auto garde = permis(requete.value("filtre", json::object()));
        const Ou<Notes> notes = mode == "bm25" ? Ou<Notes>(bm25(question, garde))
                              : mode == "exacte" ? exacte(vecteur, garde) : hybride(question, vecteur, garde);
        return notes.transform([&](const Notes &trouvees) {
            json resultats = json::array();
            for (const auto &[i, score] : classer(trouvees, kj)) resultats.push_back({{"id", id(i)}, {"score", score}});
            return resultats;
        });
    }
};

int main(int nombre, char **arguments)
{
    const std::vector<std::string> mots_recus(arguments + 1, arguments + nombre);
    if (mots_recus.empty() || mots_recus.size() > 2 || (mots_recus.size() == 2 && mots_recus[1] != "indexer")) {
        std::println(stderr, "Usage : recherche DOSSIER [indexer]");
        return 1;
    }
    try {
        const Moteur moteur(mots_recus[0]);
        if (mots_recus.size() == 2) {
            const auto indexes = moteur.indexer();
            if (!indexes) throw std::runtime_error(indexes.error());
            std::println("{}", json{{"indexes", *indexes}}.dump());
            return 0;
        }
        for (std::string ligne; std::getline(std::cin, ligne);) {
            const auto r = moteur.repondre(ligne);
            std::cout << (r ? json{{"resultats", *r}} : json{{"erreur", r.error()}}).dump() << std::endl;
        }
    } catch (const std::exception &panne) {
        std::println(stderr, "Erreur : {}", panne.what());
        return 1;
    }
}
