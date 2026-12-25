// Le meneur d'une conversation vocale : à qui le tour, quelle phrase dire, quand se taire, et combien de temps a passé.
// Il ne contient ni oreille, ni modèle, ni voix. Il lit ce qui arrive, une ligne JSON par événement, et donne des ordres.
#include <algorithm>
#include <cstdint>
#include <cstdlib>
#include <format>
#include <fstream>
#include <iostream>
#include <nlohmann/json.hpp>
#include <optional>
#include <print>
#include <ranges>
#include <set>
#include <string>
#include <vector>

using json = nlohmann::json;
using std::string, std::string_view, std::optional;
using entier = std::int64_t;
namespace rg = std::ranges;
namespace vues = std::views;

constexpr string_view BLANCS = " \t\r\n";

struct Refus : std::runtime_error {
    using std::runtime_error::runtime_error;
};

struct Reglages {
    double seuil, seuil_coupure, silence_max;
    entier trame_ms, debut_ms, coupure_ms, silence_ms, parole_min_ms;
    std::size_t mots_min, premiere_max, phrase_max, memoire;
    std::vector<string> inventions, abreviations;
    string secours;
};
NLOHMANN_DEFINE_TYPE_NON_INTRUSIVE(Reglages, seuil, seuil_coupure, silence_max, trame_ms, debut_ms, coupure_ms, silence_ms, parole_min_ms, mots_min, premiere_max,
                                   phrase_max, memoire, inventions, abreviations, secours)

struct Message {
    string role, texte;
};
NLOHMANN_DEFINE_TYPE_NON_INTRUSIVE(Message, role, texte)

struct Lecture {
    std::size_t phrase;
    entier t, duree;
};

// Une question, et sa réponse. Il n'y en a jamais deux à la fois.
struct Tour {
    entier numero, fin_parole, t_fin;
    optional<entier> t_texte = {}, t_dire = {};
    string reste = {};
    std::vector<string> mots = {}, phrases = {};                   // Ce qui n'est pas encore une phrase ; les phrases données à la voix.
    std::size_t finies = 0;
    optional<Lecture> joue = {};
    bool lu = false, complet = false;
};

static std::vector<string> decouper(string_view texte)
{
    std::vector<string> mots;
    for (std::size_t i = 0; (i = texte.find_first_not_of(BLANCS, i)) != string::npos;) {
        const std::size_t fin = std::min(texte.find_first_of(BLANCS, i), texte.size());
        mots.emplace_back(texte.substr(i, fin - i));
        i = fin;
    }
    return mots;
}

static string joindre(rg::input_range auto &&mots)
{
    string s;
    for (const string &m : mots)
        s += (s.empty() ? "" : " ") + m;
    return s;
}

static bool finit(string_view mot, std::initializer_list<string_view> signes)
{
    return rg::any_of(signes, [&](string_view s) { return mot.ends_with(s); });
}

// « 1. » ouvre une liste.
static bool numero_de_liste(string_view mot)
{
    const std::size_t n = mot.find_first_not_of("0123456789");
    return n != 0 && n != string::npos && rg::contains(std::initializer_list<string_view>{".", "!", "?", "…"}, mot.substr(n));
}

class Meneur {
    Reglages r;
    entier maintenant = 0, voix = 0, silence = 0, debut = 0, fin = 0;
    bool parole = false;
    optional<Tour> tour;
    std::set<entier> attendus;
    std::vector<Message> messages;
    json ordres = json::array();

public:
    entier numero = 0, interrompus = 0, ignores = 0;

    explicit Meneur(Reglages reglages) : r(std::move(reglages)) {}

    json traiter(const string &ligne)
    {
        ordres = json::array();
        recevoir(ligne);
        return std::move(ordres);
    }

private:
    void ordonner(json ordre) { ordres.push_back(std::move(ordre)); }

    // ---- À qui le tour ? ----
    void son(entier t, double probabilite)
    {
        const bool echo = tour && tour->joue && !parole;           // Il s'entend lui-même : on exige plus.
        const bool parle = probabilite >= (echo ? r.seuil_coupure : r.seuil);
        if (parole && parle) {
            silence = 0;
            fin = t + r.trame_ms;
        } else if (parole) {
            silence += r.trame_ms;
            if (silence >= r.silence_ms)
                finir_parole(t);
        } else if (!parle) {
            voix = 0;
        } else {
            if (voix == 0)
                debut = t;
            voix += r.trame_ms;
            if (voix < (tour ? r.coupure_ms : r.debut_ms))         // Une toux ne coupe pas une réponse.
                return;
            parole = true;
            voix = silence = 0;
            fin = t + r.trame_ms;
            interrompre(t);
            ordonner({{"ordre", "ecouter"}, {"t", t}, {"debut", debut}});
        }
    }

    void finir_parole(entier t)
    {
        parole = false;
        if (fin - debut < r.parole_min_ms)
            return ignorer(t, "trop court");
        tour = Tour{.numero = ++numero, .fin_parole = fin, .t_fin = t};
        attendus.insert(numero);
        ordonner({{"ordre", "transcrire"}, {"t", t}, {"tour", numero}, {"debut", debut}, {"fin", fin}});
    }

    void ignorer(entier t, string_view raison)
    {
        ignores++;
        ordonner({{"ordre", "ignorer"}, {"t", t}, {"raison", raison}});
    }

    void interrompre(entier t)
    {
        if (!tour)
            return;
        interrompus++;
        std::vector<string> entendu(tour->phrases.begin(), tour->phrases.begin() + static_cast<std::ptrdiff_t>(tour->finies));
        if (tour->joue) {                                          // La phrase coupée : autant de mots que de temps écoulé.
            const auto &[phrase, depart, duree] = *tour->joue;
            for (const string &m : decouper(tour->phrases[phrase - 1]) | vues::take(std::ssize(decouper(tour->phrases[phrase - 1])) * (t - depart) / duree))
                entendu.push_back(m);
        }
        const string texte = joindre(entendu);
        retenir("assistant", texte);
        ordonner({{"ordre", "taire"}, {"t", t}, {"tour", tour->numero}, {"entendu", texte}});
        tour.reset();
    }

    // ---- La mémoire : ce qui a été dit et entendu, pas ce qui a été écrit ----
    void retenir(const string &role, const string &texte)
    {
        if (texte.empty())
            return;
        if (!messages.empty() && messages.back().role == role)
            messages.back().texte += " " + texte;
        else
            messages.push_back({role, texte});
        while (messages.size() > r.memoire || (!messages.empty() && messages.front().role != "user"))
            messages.erase(messages.begin());
    }

    void recevoir_texte(entier t, entier n, const string &brut, double sans_parole)
    {
        if (!attendus.erase(n))
            return;
        const bool actuel = tour && tour->numero == n;
        const string texte = joindre(decouper(brut));
        string bas = texte;
        rg::transform(bas, bas.begin(), [](char c) { return c >= 'A' && c <= 'Z' ? static_cast<char>(c + 'a' - 'A') : c; });
        const string_view raison = texte.empty() ? "vide" : sans_parole > r.silence_max ? "silence"
                                   : rg::any_of(r.inventions, [&](const string &i) { return bas.contains(i); }) ? "invention" : "";
        if (!raison.empty()) {
            if (actuel)
                tour.reset();
            return ignorer(t, raison);
        }
        retenir("user", texte);
        if (!actuel)                                               // La personne a repris la parole : son début de phrase compte encore.
            return;
        tour->t_texte = t;
        ordonner({{"ordre", "demander"}, {"t", t}, {"tour", n}, {"messages", messages}});
    }

    // ---- Du texte qui coule aux phrases à dire ----
    void jeton(entier t, const string &texte)
    {
        tour->reste += texte;
        for (std::size_t i; (i = tour->reste.find_first_of(BLANCS)) != string::npos;) {
            const string mot = tour->reste.substr(0, i);
            tour->reste.erase(0, i + 1);
            recevoir_mot(t, mot);
        }
    }

    void recevoir_mot(entier t, string mot)
    {
        std::erase_if(mot, [](char c) { return c == '*' || c == '#' || c == '`'; });
        if (mot.empty() || mot == "-")
            return;
        auto &mots = tour->mots;
        mots.push_back(mot);
        const std::size_t n = mots.size();
        if (finit(mot, {".", "!", "?", "…"}) && !rg::contains(r.abreviations, mot) && !(n == 1 && numero_de_liste(mot)) && n >= r.mots_min)
            return dire(t, n);
        if (n < (tour->phrases.empty() ? r.premiere_max : r.phrase_max))
            return;
        for (std::size_t i = n; i >= std::max<std::size_t>(1, r.mots_min); i--)
            if (finit(mots[i - 1], {",", ";", ":"}))
                return dire(t, i);
        dire(t, n);
    }

    void dire(entier t, std::size_t n)
    {
        auto &mots = tour->mots;
        tour->phrases.push_back(joindre(mots | vues::take(n)));
        mots.erase(mots.begin(), mots.begin() + static_cast<std::ptrdiff_t>(n));
        tour->t_dire = tour->t_dire.value_or(t);
        ordonner({{"ordre", "dire"}, {"t", t}, {"tour", tour->numero}, {"phrase", tour->phrases.size()}, {"texte", tour->phrases.back()}});
    }

    void secourir(entier t)
    {
        tour->reste.clear();
        tour->mots = decouper(r.secours);
        dire(t, tour->mots.size());
    }

    void fin_reponse(entier t)
    {
        recevoir_mot(t, std::exchange(tour->reste, ""));
        if (!tour->mots.empty())
            dire(t, tour->mots.size());
        if (tour->phrases.empty())
            secourir(t);
        tour->complet = true;
        clore(t);
    }

    void panne(entier t)
    {
        attendus.erase(tour->numero);
        tour->t_texte = tour->t_texte.value_or(t);
        tour->complet = true;
        secourir(t);
    }

    // ---- La voix : ce qui est vraiment sorti du haut-parleur ----
    void lecture_debut(entier t, std::size_t phrase, entier duree)
    {
        if (tour->joue || phrase != tour->finies + 1 || phrase > tour->phrases.size())
            throw Refus("lecture inattendue");
        tour->joue = Lecture{phrase, t, duree};
        if (std::exchange(tour->lu, true))
            return;
        ordonner({{"ordre", "latence"}, {"t", t}, {"tour", tour->numero}, {"attente", tour->t_fin - tour->fin_parole}, {"transcription", *tour->t_texte - tour->t_fin},
                  {"modele", *tour->t_dire - *tour->t_texte}, {"voix", t - *tour->t_dire}, {"total", t - tour->fin_parole}});
    }

    void lecture_fin(entier t, std::size_t phrase)
    {
        if (!tour->joue || tour->joue->phrase != phrase)
            throw Refus("lecture inattendue");
        tour->joue.reset();
        tour->finies++;
        clore(t);
    }

    void clore(entier t)
    {
        if (!tour->complet || tour->finies < tour->phrases.size())
            return;
        retenir("assistant", joindre(tour->phrases));
        ordonner({{"ordre", "fini"}, {"t", t}, {"tour", tour->numero}});
        tour.reset();
    }

    // ---- Les événements ----
    static const json &exiger(const json &o, const char *nom, auto &&juste)
    {
        const auto v = o.find(nom);
        if (v == o.end() || !juste(*v))
            throw Refus(std::format("champ invalide : {}", nom));
        return *v;
    }
    static entier nombre(const json &o, const char *nom, entier minimum)
    {
        return exiger(o, nom, [&](const json &v) { return v.is_number_integer() && v.get<double>() <= 0x1p53 && v.get<entier>() >= minimum; });
    }
    static double part(const json &o, const char *nom)
    {
        return exiger(o, nom, [](const json &v) { return v.is_number() && v.get<double>() >= 0 && v.get<double>() <= 1; });
    }
    static string mots(const json &o) { return exiger(o, "texte", [](const json &v) { return v.is_string(); }); }

    void recevoir(const string &ligne)
    {
        const json o = json::parse(ligne, nullptr, false);
        if (o.is_discarded())
            throw Refus("illisible");
        const string genre = o.is_object() && o.contains("type") && o["type"].is_string() ? o["type"].get<string>() : "";
        if (!rg::contains(std::initializer_list<string_view>{"son", "texte", "jeton", "fin", "panne", "lecture"}, genre))
            throw Refus("type inconnu");
        const entier t = nombre(o, "t", 0);
        const auto avancer = [&] {
            if (t < maintenant)
                throw Refus("temps en arrière");
            maintenant = t;
        };
        if (genre == "son") {
            const double probabilite = part(o, "voix");
            avancer();
            return son(t, probabilite);
        }
        const entier n = nombre(o, "tour", 1);
        const string texte = genre == "texte" || genre == "jeton" ? mots(o) : "";
        if (genre == "texte") {
            const double sans_parole = part(o, "silence");
            avancer();
            return recevoir_texte(t, n, texte, sans_parole);
        }
        std::size_t phrase = 0;
        entier duree = 0;
        if (genre == "lecture") {
            phrase = static_cast<std::size_t>(nombre(o, "phrase", 1));
            if (exiger(o, "etat", [](const json &v) { return v == "debut" || v == "fin"; }) == "debut")
                duree = nombre(o, "duree", 1);
        }
        avancer();
        if (!tour || tour->numero != n)                            // Un tour déjà coupé : ses restes n'intéressent plus personne.
            return;
        if (!tour->t_texte && genre != "panne")
            throw Refus("réponse avant la question");
        if (tour->complet && genre != "lecture")
            throw Refus("réponse déjà complète");
        if (genre == "jeton")
            jeton(t, texte);
        else if (genre == "fin")
            fin_reponse(t);
        else if (genre == "panne")
            panne(t);
        else if (duree)
            lecture_debut(t, phrase, duree);
        else
            lecture_fin(t, phrase);
    }
};

static void ecrire(const json &o) { std::cout << o.dump(-1, ' ', false, json::error_handler_t::replace) << '\n'; }

int main()
{
    const char *chemin = std::getenv("CONVERSATION");
    std::ifstream f(chemin ? chemin : "");
    if (!f) {
        std::println(stderr, "CONVERSATION : fichier illisible");
        return 2;
    }
    const auto r = json::parse(f).get<Reglages>();
    if (r.coupure_ms < r.parole_min_ms) {                          // Sinon, un bruit couperait la réponse, puis serait ignoré : plus personne ne parlerait.
        std::println(stderr, "coupure_ms doit valoir au moins parole_min_ms");
        return 2;
    }
    Meneur m(r);
    string ligne;
    for (int n = 1; std::getline(std::cin, ligne); n++) {
        if (ligne.find_first_not_of(BLANCS) == string::npos)
            continue;
        try {
            for (const json &o : m.traiter(ligne))
                ecrire(o);
        } catch (const Refus &e) {
            ecrire({{"erreur", std::format("ligne {} : {}", n, e.what())}});
        }
        std::cout.flush();
    }
    ecrire({{"ordre", "bilan"}, {"tours", m.numero}, {"interrompus", m.interrompus}, {"ignores", m.ignores}});
}
