// Le relais d'un assistant documentaire : des versions scellées, un canari, des gardes, un journal que l'on peut rejouer.
// Une ligne JSON entre, une ligne JSON sort : question, retour, rejouer, canari, promouvoir, revenir, etat.
#include <algorithm>
#include <array>
#include <cstdint>
#include <cstdlib>
#include <curl/curl.h>
#include <filesystem>
#include <format>
#include <fstream>
#include <iostream>
#include <map>
#include <memory>
#include <nlohmann/json.hpp>
#include <openssl/sha.h>
#include <optional>
#include <print>
#include <ranges>
#include <set>
#include <string>
#include <vector>

namespace fs = std::filesystem;
using json = nlohmann::json;
using std::string, std::string_view;

constexpr std::array PIECES = {"prompt", "modele", "parametres", "index", "gardes", "jeu"};

struct Refus : std::runtime_error {
    using std::runtime_error::runtime_error;
};

string empreinte(string_view texte)
{
    std::array<unsigned char, SHA256_DIGEST_LENGTH> h;
    SHA256(reinterpret_cast<const unsigned char*>(texte.data()), texte.size(), h.data());
    return std::ranges::fold_left(h, string(), [](string s, unsigned char o) { return std::move(s) + std::format("{:02x}", o); });
}

/// Une version est la somme de ses pièces : changer un octet de l'une change le nom de l'ensemble.
string identifiant(const json& pieces)
{
    string tout;
    for (const auto* p : PIECES) tout += std::format("{}\n{}\n", p, empreinte(pieces.at(p).get_ref<const string&>()));
    return empreinte(tout).substr(0, 12);
}

std::uint32_t fnv(string_view texte)
{
    return std::ranges::fold_left(texte, 2166136261u, [](std::uint32_t h, char c) { return (h ^ static_cast<unsigned char>(c)) * 16777619u; });
}

/// A à Z seulement : le même résultat dans tous les langages.
string minuscules(string texte)
{
    for (char& c : texte)
        if (c >= 'A' && c <= 'Z') c += 32;
    return texte;
}

/// Lettres et chiffres ASCII, ou octets non ASCII, au moins quatre.
std::set<string> mots(const string& texte)
{
    std::set<string> m;
    string mot;
    for (const char c : minuscules(texte) + ' ') {
        if (static_cast<unsigned char>(c) >= 128 || (c >= 'a' && c <= 'z') || (c >= '0' && c <= '9')) {
            mot += c;
            continue;
        }
        if (mot.size() >= 4) m.insert(mot);
        mot.clear();
    }
    return m;
}

/// Longueur en octets des n premiers caractères, ou rien si le texte n'en a pas plus de n.
std::optional<std::size_t> couper(string_view texte, std::size_t n)
{
    std::size_t vus = 0;
    for (std::size_t i = 0; i < texte.size(); i++)
        if ((texte[i] & 0xC0) != 0x80 && vus++ == n) return i;
    return std::nullopt;
}

bool contient(const string& texte, const std::vector<string>& interdits)
{
    return std::ranges::any_of(interdits, [bas = minuscules(texte)](const string& x) { return bas.contains(x); });
}

string lire(const fs::path& chemin)
{
    std::ifstream f(chemin, std::ios::binary);
    if (!f) throw std::runtime_error(chemin.string() + " : illisible");
    return {std::istreambuf_iterator(f), {}};
}

auto lignes(const string& texte)
{
    return texte | std::views::split('\n') | std::views::transform([](auto l) { return string_view(l); }) | std::views::filter([](string_view l) { return l.find_first_not_of(" \t\r") != l.npos; });
}

struct Passage {
    string id, texte;
    std::set<string> mots;
};

struct Version {
    string id, prompt, modele, repli;
    json temperature, max_tokens;
    std::size_t passages, longueur_max;
    std::vector<string> entree, sortie;
    bool source;
    std::vector<Passage> index;
};

Version ouvrir(const fs::path& chemin)
{
    const auto s = json::parse(lire(chemin));
    const auto& p = s.at("pieces");
    const string id = s.at("id");
    if (id != chemin.stem().string() || id != identifiant(p))
        throw std::runtime_error(chemin.filename().string() + " : la version a été modifiée après avoir été scellée");
    const auto r = json::parse(p.at("parametres").get<string>()), g = json::parse(p.at("gardes").get<string>());
    Version v{id, p.at("prompt"), p.at("modele"), g.at("repli"), r.at("temperature"), r.at("max_tokens"), r.at("passages"), g.at("longueur_max"), g.at("entree"), g.at("sortie"), g.at("source"), {}};
    for (const auto l : lignes(p.at("index").get_ref<const string&>())) {
        const auto i = json::parse(l);
        v.index.push_back({i.at("id"), i.at("texte"), mots(i.at("texte"))});
    }
    return v;
}

struct Demande {
    std::vector<string> passages;
    string message;
};

/// Tout ce qui part vers le modèle, reconstruit à l'identique depuis la version et la question.
Demande preparer(const Version& v, const string& question)
{
    const auto q = mots(question);
    std::vector<std::pair<std::ptrdiff_t, const Passage*>> notes;
    for (const auto& p : v.index)
        if (const auto n = std::ranges::count_if(q, [&](const string& m) { return p.mots.contains(m); })) notes.emplace_back(n, &p);
    std::ranges::stable_sort(notes, std::greater{}, &decltype(notes)::value_type::first);
    Demande d{{}, "Passages :\n"};
    for (const auto& [_, p] : notes | std::views::take(v.passages)) {
        d.passages.push_back(p->id);
        d.message += std::format("[{}] {}\n", p->id, p->texte);
    }
    d.message += "\nQuestion : " + question;
    return d;
}

struct Reponse {
    string texte, modele;
    std::int64_t jetons;
};

struct Mesure {
    int n = 0, rates = 0;
    double taux() const { return static_cast<double>(rates) / n; }
};

string env(const char* nom, const char* defaut = nullptr)
{
    const char* v = std::getenv(nom);
    if (!v && !defaut) throw std::runtime_error(string(nom) + " manque");
    return v ? v : defaut;
}

class Relais {
    fs::path chemin = env("ETAT"), journal = env("JOURNAL");
    string url = env("LLM_BASE_URL");
    int minimum = std::stoi(env("MINIMUM", "20"));
    double marge = std::stod(env("MARGE", "0.1"));
    std::map<string, Version> versions;
    json etat, compteurs = json::object();
    std::map<string, json> traces;
    std::map<string, Mesure> essai;

    json enregistrer(const json& changements)
    {
        etat.update(changements);
        essai.clear();                                             // Une nouvelle comparaison commence.
        const fs::path provisoire = chemin.string() + ".tmp";
        std::ofstream(provisoire) << etat.dump() << '\n';
        fs::rename(provisoire, chemin);
        return etat;
    }

    bool canari() const { return etat.contains("canari") && etat["canari"].is_string(); }

    /// La même personne reste du même côté. Augmenter la part ne fait qu'ajouter des personnes.
    const Version& choisir(const string& utilisateur) const
    {
        return versions.at(canari() && fnv(utilisateur) % 100 < etat["part"].get<unsigned>() ? etat["canari"] : etat["stable"]);
    }

    void compter(const string& version, const char* cle, std::int64_t n = 1)
    {
        if (!compteurs.contains(version)) compteurs[version] = {{"demandes", 0}, {"gardes", 0}, {"mauvais", 0}, {"pannes", 0}, {"modele_inattendu", 0}, {"jetons", 0}};
        auto& c = compteurs[version][cle];
        c = c.get<std::int64_t>() + n;
    }

    /// Le canari échoue-t-il nettement plus que la version stable, pendant la même période ?
    json signaler(json r)
    {
        if (!canari()) return r;
        const string nom = etat["canari"], stable = etat["stable"];
        const Mesure c = essai[nom], s = essai[stable];
        if (c.n < minimum || s.n == 0 || c.taux() <= s.taux() + marge) return r;
        enregistrer({{"canari", nullptr}, {"part", 0}});
        r["evenement"] = std::format("retour arrière : {} échoue {} fois sur {}, {} {} fois sur {}", nom, c.rates, c.n, stable, s.rates, s.n);
        return r;
    }

    std::optional<Reponse> appeler(const Version& v, const string& utilisateur) const
    {
        const string envoi = json{{"model", v.modele}, {"temperature", v.temperature}, {"max_tokens", v.max_tokens},
                                  {"messages", {{{"role", "system"}, {"content", v.prompt}}, {{"role", "user"}, {"content", utilisateur}}}}}.dump();
        const std::unique_ptr<CURL, decltype(&curl_easy_cleanup)> client(curl_easy_init(), curl_easy_cleanup);
        const std::unique_ptr<curl_slist, decltype(&curl_slist_free_all)> entetes(curl_slist_append(nullptr, "Content-Type: application/json"), curl_slist_free_all);
        const string adresse = url + "/chat/completions";
        string recu;
        curl_easy_setopt(client.get(), CURLOPT_URL, adresse.c_str());
        curl_easy_setopt(client.get(), CURLOPT_HTTPHEADER, entetes.get());
        curl_easy_setopt(client.get(), CURLOPT_POSTFIELDS, envoi.c_str());
        curl_easy_setopt(client.get(), CURLOPT_TIMEOUT, 60L);
        curl_easy_setopt(client.get(), CURLOPT_FAILONERROR, 1L);
        curl_easy_setopt(client.get(), CURLOPT_WRITEDATA, &recu);
        curl_easy_setopt(client.get(), CURLOPT_WRITEFUNCTION, +[](char* o, std::size_t un, std::size_t n, void* ou) -> std::size_t {
            static_cast<string*>(ou)->append(o, un * n);
            return un * n;
        });
        if (curl_easy_perform(client.get()) != CURLE_OK) return std::nullopt;
        try {
            const auto d = json::parse(recu);
            const auto& u = d.at("usage");
            return Reponse{d.at("choices").at(0).at("message").at("content"), d.at("model"), u.at("prompt_tokens").get<std::int64_t>() + u.at("completion_tokens").get<std::int64_t>()};
        } catch (const json::exception&) {
            return std::nullopt;
        }
    }

    json repondre(const string& question, const string& utilisateur)
    {
        const Version& v = choisir(utilisateur);
        json e = {{"trace", std::format("t{}", traces.size() + 1)}, {"version", v.id}, {"personne", std::format("{:08x}", fnv(utilisateur))}, {"question", question},
                  {"passages", json::array()}, {"demande", nullptr}, {"brut", nullptr}, {"modele", nullptr}, {"jetons", 0}, {"garde", nullptr}};
        string garde;
        std::vector<string> sources;
        std::optional<Reponse> r;
        if (const auto fin = couper(question, v.longueur_max)) {
            garde = "entree : trop longue";
            e["question"] = question.substr(0, *fin);
        } else if (contient(question, v.entree)) {
            garde = "entree : interdite";
        } else if (const auto d = preparer(v, question); d.passages.empty()) {
            garde = "entree : aucun passage";
        } else {
            e["passages"] = d.passages;
            e["demande"] = empreinte(v.prompt + "\n" + d.message);
            if ((r = appeler(v, d.message))) {
                e.update({{"brut", r->texte}, {"modele", r->modele}, {"jetons", r->jetons}});
                std::ranges::copy_if(d.passages, std::back_inserter(sources), [&](const string& i) { return r->texte.contains("[" + i + "]"); });
                if (contient(r->texte, v.sortie)) garde = "sortie : interdite";
                else if (v.source && sources.empty()) garde = "sortie : sans source";
            } else garde = "panne";
        }
        if (!garde.empty()) e["garde"] = garde;
        traces[e["trace"]] = e;
        std::ofstream f(journal, std::ios::app);
        if (!(f << e.dump() << '\n' << std::flush)) throw std::runtime_error("journal impossible à écrire");

        compter(v.id, "demandes");
        compter(v.id, "jetons", r ? r->jetons : 0);
        if (!garde.empty()) compter(v.id, garde == "panne" ? "pannes" : "gardes");
        auto& m = essai[v.id];
        m.n++, m.rates += garde == "panne" || garde.starts_with("sortie");
        json o = {{"trace", e["trace"]}, {"version", v.id}, {"reponse", garde.empty() ? r->texte : v.repli}, {"sources", garde.empty() ? sources : std::vector<string>{}}, {"garde", e["garde"]}};
        if (r && r->modele != v.modele) {
            compter(v.id, "modele_inattendu");
            o["alerte"] = std::format("modèle inattendu : {} au lieu de {}", r->modele, v.modele);
        }
        return signaler(std::move(o));
    }

    json& trace(const string& t)
    {
        const auto e = traces.find(t);
        if (e == traces.end()) throw Refus("trace inconnue");
        return e->second;
    }

    json noter(const string& t, const json& avis)
    {
        json& e = trace(t);
        if (avis != "bon" && avis != "mauvais") throw Refus("avis : bon ou mauvais");
        if (e.contains("avis")) throw Refus("trace déjà notée");
        e["avis"] = avis;                                          // En mémoire seulement : le journal ne se réécrit pas.
        if (avis == "mauvais") {
            compter(e["version"], "mauvais");
            if (e["garde"].is_null()) essai[e["version"]].rates++; // Une réponse déjà comptée en échec ne l'est pas deux fois.
        }
        return signaler({{"note", t}, {"avis", avis}});
    }

    json rejouer(const string& t)
    {
        const json& e = trace(t);
        if (e.at("demande").is_null()) throw Refus("aucun appel au modèle à rejouer");
        const auto v = versions.find(e.at("version"));
        if (v == versions.end()) throw Refus(std::format("version {} introuvable", e.at("version").get<string>()));
        const auto d = preparer(v->second, e.at("question"));
        const auto r = appeler(v->second, d.message);
        if (!r) throw Refus("panne");
        return {{"rejeu", t}, {"version", v->first}, {"meme_demande", json(d.passages) == e.at("passages") && e.at("demande") == json(empreinte(v->second.prompt + "\n" + d.message))},
                {"meme_modele", e.at("modele") == json(r->modele)}, {"meme_reponse", e.at("brut") == json(r->texte)}, {"avant", e.at("brut")}, {"apres", r->texte}};
    }

public:
    Relais()
    {
        if (url.ends_with('/')) url.pop_back();
        for (const auto& f : fs::directory_iterator(env("VERSIONS")))
            if (f.path().extension() == ".json") versions.emplace(f.path().stem().string(), ouvrir(f.path()));
        etat = json::parse(lire(chemin));
        for (const auto& v : {etat.at("stable"), etat.value("canari", json())})
            if (v.is_string() && !versions.contains(v)) throw std::runtime_error(std::format("version {} introuvable", v.get<string>()));
        if (fs::exists(journal)) {
            const auto ancien = lire(journal);
            for (const auto l : lignes(ancien)) {
                auto e = json::parse(l);
                const string t = e.at("trace");
                traces.emplace(t, std::move(e));
            }
        }
    }

    json ordre(string_view ligne)
    {
        json o = json::parse(ligne, nullptr, false);
        if (o.is_discarded()) throw Refus("json");
        if (!o.is_object()) throw Refus("ordre inconnu");
        const auto texte = [&](const char* c) { return o.contains(c) && o[c].is_string(); };
        const auto vrai = [&](const char* c) { return o.contains(c) && o[c] == true; };
        if (texte("question") && texte("utilisateur") && o["question"].get_ref<const string&>().find_first_not_of(" \t\r\n") != string::npos) return repondre(o["question"], o["utilisateur"]);
        if (texte("retour")) return noter(o["retour"], o.value("avis", json()));
        if (texte("rejouer")) return rejouer(o["rejouer"]);
        if (texte("canari")) {
            const auto part = o.value("part", json());
            if (!versions.contains(o["canari"])) throw Refus("version inconnue");
            if (o["canari"] == etat["stable"]) throw Refus("cette version est déjà en service");
            if (!part.is_number_integer() || part < 1 || part > 99) throw Refus("part : de 1 à 99");
            return enregistrer({{"canari", o["canari"]}, {"part", part}});
        }
        if (vrai("promouvoir")) {
            if (!canari()) throw Refus("aucun canari");
            return enregistrer({{"stable", etat["canari"]}, {"precedente", etat["stable"]}, {"canari", nullptr}, {"part", 0}});
        }
        if (vrai("revenir")) {
            if (canari()) return enregistrer({{"canari", nullptr}, {"part", 0}});
            if (!etat.contains("precedente") || etat["precedente"].is_null()) throw Refus("aucune version précédente");
            return enregistrer({{"stable", etat["precedente"]}, {"precedente", etat["stable"]}});
        }
        if (vrai("etat")) return {{"stable", etat["stable"]}, {"canari", etat.value("canari", json())}, {"part", etat["part"]}, {"versions", compteurs}};
        throw Refus("ordre inconnu");
    }
};

int main()
{
    curl_global_init(CURL_GLOBAL_DEFAULT);
    std::unique_ptr<Relais> relais;
    try {
        relais = std::make_unique<Relais>();
    } catch (const std::exception& e) {
        std::println(stderr, "démarrage refusé : {}", e.what());
        return 2;
    }
    for (string ligne; std::getline(std::cin, ligne);) {
        json r;
        try {
            r = relais->ordre(ligne);
        } catch (const Refus& e) {
            r = {{"erreur", e.what()}};
        }
        std::println("{}", r.dump());
        std::fflush(stdout);
    }
    curl_global_cleanup();
}
