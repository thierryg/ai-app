// Banc d'essai de prompts : évaluer une version sur des cas, comparer deux versions, décider.
#include <algorithm>
#include <atomic>
#include <cctype>
#include <cmath>
#include <cstdlib>
#include <curl/curl.h>
#include <exception>
#include <filesystem>
#include <fstream>
#include <iterator>
#include <map>
#include <memory>
#include <mutex>
#include <nlohmann/json.hpp>
#include <openssl/evp.h>
#include <optional>
#include <print>
#include <sstream>
#include <string>
#include <strings.h>
#include <thread>
#include <vector>

using json = nlohmann::ordered_json;
namespace fs = std::filesystem;

struct Usage : std::runtime_error { using std::runtime_error::runtime_error; };        // Rien ne doit partir vers le modèle.
struct Incomplet : std::runtime_error { using std::runtime_error::runtime_error; };    // Pas de rapport partiel.

std::string reglage(const char* nom, const char* defaut) {
    const char* valeur = std::getenv(nom);
    return valeur && *valeur ? valeur : defaut;
}

std::string lire(const fs::path& chemin) {
    std::ifstream flux(chemin, std::ios::binary);
    if (!flux) throw Usage("fichier illisible : " + chemin.string());
    return {std::istreambuf_iterator<char>(flux), {}};
}

std::vector<json> lire_jsonl(const fs::path& chemin) {
    std::vector<json> lignes;
    std::istringstream flux(lire(chemin));
    for (std::string ligne; std::getline(flux, ligne);)
        if (ligne.find_first_not_of(" \t\r") != std::string::npos) lignes.push_back(json::parse(ligne));
    return lignes;
}

struct Exemple { std::string entree, attendu; };
struct Cas { std::string id, entree, attendu; };
struct Prompt { std::string consigne, empreinte; std::vector<std::string> etiquettes; std::vector<Exemple> exemples; };

/// Une version de prompt est un dossier. Son empreinte change dès qu'un octet change.
std::string empreinte(const fs::path& dossier) {
    std::string tout;
    for (const char* nom : {"consigne.md", "exemples.jsonl", "etiquettes.txt"})
        if (fs::exists(dossier / nom)) {
            const auto octets = lire(dossier / nom);
            tout += std::format("{}\n{}\n{}", nom, octets.size(), octets);
        }
    unsigned char resume[EVP_MAX_MD_SIZE];
    EVP_Digest(tout.data(), tout.size(), resume, nullptr, EVP_sha256(), nullptr);
    std::string hexa;
    for (int i = 0; i < 6; ++i) hexa += std::format("{:02x}", resume[i]);
    return hexa;
}

/// Remplace {{nom}}. Une variable inconnue est une erreur, jamais un trou dans la consigne.
std::string remplir(const std::string& modele, const std::map<std::string, std::string>& variables) {
    std::string texte;
    for (std::string_view reste = modele; !reste.empty();) {
        const auto fin = reste.starts_with("{{") ? reste.find("}}") : std::string_view::npos;
        const std::string nom(fin == std::string_view::npos ? "" : reste.substr(2, fin - 2));
        if (nom.empty() || !std::ranges::all_of(nom, [](unsigned char c) { return std::isalnum(c) || c == '_'; })) {
            texte += reste[0];
            reste.remove_prefix(1);
            continue;
        }
        if (!variables.contains(nom)) throw Usage("variable inconnue dans la consigne : " + nom);
        texte += variables.at(nom);
        reste.remove_prefix(fin + 2);
    }
    const auto debut = texte.find_first_not_of(" \t\r\n");
    return debut == std::string::npos ? "" : texte.substr(debut, texte.find_last_not_of(" \t\r\n") - debut + 1);
}

Prompt charger(const fs::path& dossier) {
    Prompt p;
    p.empreinte = empreinte(dossier);
    std::string liste;
    std::istringstream mots(lire(dossier / "etiquettes.txt"));
    for (std::string mot; mots >> mot; p.etiquettes.push_back(mot)) liste += (liste.empty() ? "" : ", ") + mot;
    p.consigne = remplir(lire(dossier / "consigne.md"), {{"etiquettes", liste}});
    if (fs::exists(dossier / "exemples.jsonl"))
        for (const auto& e : lire_jsonl(dossier / "exemples.jsonl")) p.exemples.push_back({e.at("entree"), e.at("attendu")});
    return p;
}

/// Entoure les données de balises qu'elles ne peuvent pas refermer elles-mêmes.
std::string encadrer(const std::string& donnees) {
    const auto commence = [&](std::size_t i, std::string_view balise) { return strncasecmp(donnees.c_str() + i, balise.data(), balise.size()) == 0; };
    std::string texte = "<message>\n";
    for (std::size_t i = 0; i < donnees.size(); ++i) {
        if (commence(i, "<message>") || commence(i, "</message>")) texte += "&lt;";
        else texte += donnees[i];
    }
    return texte + "\n</message>";
}

json messages(const Prompt& p, const std::string& entree) {
    json liste = json::array({{{"role", "system"}, {"content", p.consigne}}});
    for (const auto& e : p.exemples) {
        liste.push_back({{"role", "user"}, {"content", encadrer(e.entree)}});
        liste.push_back({{"role", "assistant"}, {"content", e.attendu}});
    }
    liste.push_back({{"role", "user"}, {"content", encadrer(entree)}});
    return liste;
}

/// Ramène la réponse à une étiquette connue, ou rien. Aucune devinette : une phrase est hors format.
std::optional<std::string> interpreter(const Prompt& p, std::string_view texte) {
    // Une lettre accentuée occupe deux octets : on compare des morceaux de texte, pas des caractères isolés.
    static constexpr std::string_view BORDS[] = {" ", "\t", "\r", "\n", ".", "*", "\"", "'", "`", "«", "»", "\u00a0", "\u202f"};
    static constexpr std::pair<std::string_view, char> ACCENTS[] = {{"é", 'e'}, {"è", 'e'}, {"ê", 'e'}, {"É", 'e'}, {"È", 'e'}, {"Ê", 'e'}, {"à", 'a'},
        {"À", 'a'}, {"ù", 'u'}, {"û", 'u'}, {"Ù", 'u'}, {"Û", 'u'}, {"ô", 'o'}, {"Ô", 'o'}, {"î", 'i'}, {"Î", 'i'}, {"ç", 'c'}, {"Ç", 'c'}};
    for (bool encore = true; encore;) {
        encore = false;
        for (const auto b : BORDS) {
            if (texte.starts_with(b)) { texte.remove_prefix(b.size()); encore = true; }
            if (texte.ends_with(b)) { texte.remove_suffix(b.size()); encore = true; }
        }
    }
    std::string mot;
    while (!texte.empty()) {
        const auto accent = std::ranges::find_if(ACCENTS, [&](const auto& a) { return texte.starts_with(a.first); });
        const bool trouve = accent != std::end(ACCENTS);
        mot += trouve ? accent->second : texte[0] >= 'A' && texte[0] <= 'Z' ? static_cast<char>(texte[0] + 32) : texte[0];
        texte.remove_prefix(trouve ? accent->first.size() : 1);
    }
    return std::ranges::contains(p.etiquettes, mot) ? std::optional(mot) : std::nullopt;
}

std::pair<std::string, long> appeler(const json& liste) {
    const std::unique_ptr<CURL, decltype(&curl_easy_cleanup)> client(curl_easy_init(), curl_easy_cleanup);
    curl_slist* brut = curl_slist_append(nullptr, "Content-Type: application/json");
    if (const auto cle = reglage("LLM_API_KEY", ""); !cle.empty()) brut = curl_slist_append(brut, ("Authorization: Bearer " + cle).c_str());
    const std::unique_ptr<curl_slist, decltype(&curl_slist_free_all)> entetes(brut, curl_slist_free_all);
    const auto url = reglage("LLM_BASE_URL", "") + "/chat/completions";
    const auto corps = json{{"model", reglage("LLM_MODEL", "faux-llm-1")}, {"messages", liste}, {"temperature", 0}, {"max_completion_tokens", 16}}.dump();
    std::string recu;
    curl_easy_setopt(client.get(), CURLOPT_URL, url.c_str());
    curl_easy_setopt(client.get(), CURLOPT_HTTPHEADER, entetes.get());
    curl_easy_setopt(client.get(), CURLOPT_POSTFIELDS, corps.c_str());
    curl_easy_setopt(client.get(), CURLOPT_TIMEOUT, 60L);
    curl_easy_setopt(client.get(), CURLOPT_NOSIGNAL, 1L);
    curl_easy_setopt(client.get(), CURLOPT_WRITEDATA, &recu);
    curl_easy_setopt(client.get(), CURLOPT_WRITEFUNCTION, +[](char* octets, std::size_t un, std::size_t n, void* ou) {
        static_cast<std::string*>(ou)->append(octets, un * n);
        return un * n;
    });
    const int essais = std::stoi(reglage("ESSAIS", "3"));
    for (int essai = 1;; ++essai) {
        recu.clear();
        const auto issue = curl_easy_perform(client.get());
        long code = 0;
        curl_easy_getinfo(client.get(), CURLINFO_RESPONSE_CODE, &code);
        if (issue == CURLE_OK && code == 200) {
            const auto r = json::parse(recu, nullptr, false);
            try {
                const auto& contenu = r.at("choices").at(0).at("message").at("content");
                return {contenu.is_null() ? "" : contenu.get<std::string>(), r.at("usage").at("total_tokens").get<long>()};
            } catch (const json::exception&) {
                throw Incomplet("réponse illisible");
            }
        }
        const bool passager = issue != CURLE_OK || code == 429 || code >= 500;
        if (!passager || essai >= essais) throw Incomplet(issue == CURLE_OK ? std::format("code {}", code) : curl_easy_strerror(issue));
        std::this_thread::sleep_for(std::chrono::milliseconds(std::stoi(reglage("ATTENTE_MS", "500"))) * (1 << (essai - 1)));
    }
}

json evaluer(const Prompt& prompt, const std::vector<Cas>& cas) {
    std::vector<json> lignes(cas.size());
    std::atomic<std::size_t> suivant = 0;
    std::atomic<long> jetons = 0;
    std::exception_ptr echec;
    std::mutex verrou;
    {
        std::vector<std::jthread> fils;
        for (int f = std::stoi(reglage("PARALLELE", "4")); f > 0; --f)
            fils.emplace_back([&] {
                try {
                    for (std::size_t i; (i = suivant++) < cas.size();) {
                        const auto [texte, consommes] = appeler(messages(prompt, cas[i].entree));
                        const auto obtenu = interpreter(prompt, texte);
                        jetons += consommes;
                        lignes[i] = {{"id", cas[i].id}, {"attendu", cas[i].attendu}, {"obtenu", obtenu ? json(*obtenu) : json(nullptr)}, {"juste", obtenu == cas[i].attendu}};
                    }
                } catch (...) {                         // Une exception qui sort d'un fil arrête tout le programme : on la garde.
                    suivant = cas.size();               // Inutile de payer les cas suivants.
                    const std::scoped_lock garde(verrou);
                    echec = std::current_exception();
                }
            });
    }
    if (echec) std::rethrow_exception(echec);           // Relancée ici, dans le fil principal.
    return {{"version", prompt.empreinte}, {"reussis", std::ranges::count_if(lignes, [](const json& l) { return l["juste"].get<bool>(); })},
            {"total", lignes.size()}, {"hors_format", std::ranges::count_if(lignes, [](const json& l) { return l["obtenu"].is_null(); })},
            {"jetons", jetons.load()}, {"cas", lignes}};
}

/// Test des signes : si le changement ne valait rien, quelle chance d'un écart au moins aussi grand ?
double probabilite(std::size_t gagnes, std::size_t perdus) {
    const auto n = static_cast<double>(gagnes + perdus);
    double terme = -n * std::log(2.0), total = 0;
    for (double k = 0; k <= static_cast<double>(std::min(gagnes, perdus)); ++k) {
        total += std::exp(terme);
        if (k < n) terme += std::log(n - k) - std::log(k + 1);
    }
    return std::min(1.0, 2 * total);
}

std::pair<json, int> comparer(const json& reference, const json& candidat, double seuil) {
    const auto ranger = [](const json& rapport) {
        std::map<std::string, std::pair<std::string, bool>> cas;    // Trié par identifiant.
        for (const auto& c : rapport.at("cas")) cas[c.at("id")] = {c.at("attendu"), c.at("juste")};
        return cas;
    };
    const auto avant = ranger(reference), apres = ranger(candidat);
    if (avant.empty() || !std::ranges::equal(avant, apres, [](const auto& a, const auto& b) { return a.first == b.first && a.second.first == b.second.first; }))
        throw Usage("les deux rapports ne portent pas sur les mêmes cas");
    std::vector<std::string> gagnes, perdus;
    for (const auto& [id, a] : avant)
        if (const bool juste = apres.at(id).second; juste != a.second) (juste ? gagnes : perdus).push_back(id);
    const double p = probabilite(gagnes.size(), perdus.size());
    const auto [decision, code] = perdus.size() > gagnes.size() ? std::pair{"refuser", 3}    // La charge de la preuve revient au changement.
                                : gagnes.size() > perdus.size() && p <= seuil ? std::pair{"accepter", 0} : std::pair{"indecis", 4};
    return {{{"gagnes", gagnes}, {"perdus", perdus}, {"p", std::round(p * 1e4) / 1e4}, {"decision", decision}}, code};
}

int principal(const std::vector<std::string>& a) {
    if (a.size() == 3 && a[0] == "evaluer" && std::getenv("LLM_BASE_URL")) {
        const auto prompt = charger(a[1]);
        std::vector<Cas> cas;
        for (const auto& c : lire_jsonl(a[2])) cas.push_back({c.at("id"), c.at("entree"), c.at("attendu")});
        std::println("{}", evaluer(prompt, cas).dump());
        return 0;
    }
    if (a.size() == 3 && a[0] == "comparer") {
        const auto [resultat, code] = comparer(json::parse(lire(a[1])), json::parse(lire(a[2])), std::stod(reglage("SEUIL", "0.05")));
        std::println("{}", resultat.dump());
        return code;
    }
    throw Usage("usage : LLM_BASE_URL=… banc evaluer DOSSIER cas.jsonl | banc comparer reference.json candidat.json");
}

int main(int n, char** arguments) {
    curl_global_init(CURL_GLOBAL_DEFAULT);
    try {
        return principal({arguments + 1, arguments + n});
    } catch (const Incomplet& erreur) {
        std::println(stderr, "erreur : évaluation incomplète, {}", erreur.what());
        return 1;
    } catch (const std::exception& erreur) {
        std::println(stderr, "erreur : {}", erreur.what());
        return 2;
    }
}
