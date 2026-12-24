/// Un très petit moteur de workflows durables. Il fait à la vue de tous ce qu'un SDK fait sans le dire : relire et rejouer.
///
/// Le principe tient en trois phrases. À chaque réveil, le serveur envoie toute l'histoire, et la fonction repart du début.
/// Ce que l'histoire contient déjà est rendu aussitôt. Au premier résultat manquant, on s'arrête, et on envoie les demandes nouvelles.
#pragma once
#include "proto.hpp"

#include <openssl/evp.h>

#include <format>
#include <functional>
#include <nlohmann/json.hpp>
#include <map>
#include <optional>
#include <thread>

namespace moteur {
using json = nlohmann::json;
using namespace std::chrono_literals;

// ---- L'histoire ----

enum Genre { COMMENCE = 1, TERMINE = 2, ACTIVITE = 10, REUSSITE = 12, ECHEC = 13, DELAI = 14, MINUTEUR = 17, SONNERIE = 18, MARQUE = 25, MESSAGE = 26 };

struct Evenement {
    long id = 0, lien = 0;       // lien : le numéro de l'événement auquel celui-ci répond.
    int genre = 0;
    std::string nom, texte;      // texte : du JSON, ou le message d'une erreur.
};

/// Un pas dans un message : le numéro du champ en Protocol Buffers, son nom en JSON.
struct Pas { int champ; std::string_view cle; };
using Chemin = std::vector<Pas>;
struct Forme {
    int genre;
    std::string_view type;
    Pas details;
    Chemin nom, texte, lien;
};

/// Où trouver ce qui nous intéresse. Les autres événements sont ignorés.
inline const std::vector<Forme>& formes() {
    static const Pas VALEURS{1, "payloads"}, DONNEE{2, "data"}, NUMERO{2, "scheduledEventId"};
    static const Chemin RAISON{{1, "failure"}, {1, "message"}};
    static const std::vector<Forme> F{
        {COMMENCE, "WORKFLOW_EXECUTION_STARTED", {6, "workflowExecutionStartedEventAttributes"}, {{28, "workflowId"}}, {{6, "input"}, VALEURS, DONNEE}, {}},
        {TERMINE, "WORKFLOW_EXECUTION_COMPLETED", {7, "workflowExecutionCompletedEventAttributes"}, {}, {}, {}},
        {ACTIVITE, "ACTIVITY_TASK_SCHEDULED", {15, "activityTaskScheduledEventAttributes"}, {{1, "activityId"}}, {}, {}},
        {REUSSITE, "ACTIVITY_TASK_COMPLETED", {17, "activityTaskCompletedEventAttributes"}, {}, {{1, "result"}, VALEURS, DONNEE}, {NUMERO}},
        {ECHEC, "ACTIVITY_TASK_FAILED", {18, "activityTaskFailedEventAttributes"}, {}, RAISON, {NUMERO}},
        {DELAI, "ACTIVITY_TASK_TIMED_OUT", {19, "activityTaskTimedOutEventAttributes"}, {}, RAISON, {NUMERO}},
        {MINUTEUR, "TIMER_STARTED", {20, "timerStartedEventAttributes"}, {{1, "timerId"}}, {}, {}},
        {SONNERIE, "TIMER_FIRED", {21, "timerFiredEventAttributes"}, {}, {}, {{2, "startedEventId"}}},
        {MARQUE, "MARKER_RECORDED", {25, "markerRecordedEventAttributes"}, {{1, "markerName"}}, {}, {}},
        {MESSAGE, "WORKFLOW_EXECUTION_SIGNALED", {26, "workflowExecutionSignaledEventAttributes"}, {{1, "signalName"}}, {{2, "input"}, VALEURS, DONNEE}, {}},
    };
    return F;
}

inline std::string_view type_de(int genre) {
    for (const auto& f : formes()) if (f.genre == genre) return f.type;
    return "";
}

inline std::string suivre(std::string_view m, const Chemin& chemin) {
    for (auto [champ, _] : chemin) m = proto::Lu(m).texte(champ);
    return std::string(m);
}

/// Une histoire reçue du serveur.
inline std::vector<Evenement> lire(std::string_view histoire) {
    std::vector<Evenement> lus;
    for (auto e : proto::Lu(histoire).tous(1)) {
        proto::Lu m(e);
        for (const auto& f : formes())
            if (f.genre == int(m.nombre(3))) {
                auto d = m.texte(f.details.champ);
                long lien = f.lien.empty() ? 0 : long(proto::Lu(d).nombre(f.lien[0].champ));
                lus.push_back({long(m.nombre(1)), lien, f.genre, suivre(d, f.nom), suivre(d, f.texte)});
            }
    }
    return lus;
}

inline std::string suivre(const json& m, const Chemin& chemin) {
    const json* ici = &m;
    for (auto [_, cle] : chemin) {
        if (ici->is_array()) ici = &ici->at(0);
        if (!ici->contains(cle)) return "";
        ici = &ici->at(std::string(cle));
    }
    if (chemin.empty()) return "";
    auto texte = ici->get<std::string>();
    if (chemin.back().cle != "data") return texte;
    std::string clair(texte.size() / 4 * 3 + 1, '\0');   // Les données sont en base 64.
    int n = EVP_DecodeBlock(reinterpret_cast<unsigned char*>(clair.data()), reinterpret_cast<const unsigned char*>(texte.data()), int(texte.size()));
    if (n < 0) throw std::runtime_error("histoire illisible");
    clair.resize(n - (texte.ends_with("==") ? 2 : texte.ends_with("=") ? 1 : 0));
    return clair;
}

/// Une histoire enregistrée par « temporal workflow show --output json ».
inline std::vector<Evenement> lire(const json& histoire) {
    std::vector<Evenement> lus;
    for (const auto& e : histoire.at("events"))
        for (const auto& f : formes())
            if (e.at("eventType") == "EVENT_TYPE_" + std::string(f.type)) {
                const auto& d = e.at(std::string(f.details.cle));
                auto lien = suivre(d, f.lien);
                lus.push_back({std::stol(e.at("eventId").get<std::string>()), lien.empty() ? 0 : std::stol(lien), f.genre, suivre(d, f.nom), suivre(d, f.texte)});
            }
    return lus;
}

// ---- Le rejeu ----

struct Suspendu {};                                       // Il manque un résultat. Ce n'est pas une erreur : on reviendra.
struct Echec : std::runtime_error { using runtime_error::runtime_error; };       // Une activité a renoncé.
struct Divergence : std::runtime_error { using runtime_error::runtime_error; };  // Le code ne correspond plus à l'histoire.

struct Reprise { std::chrono::milliseconds delai = 5s; int essais = 4; std::chrono::milliseconds attente_max = 0ms; };

/// Ce que voit un workflow. Tout ce qui dépend du monde passe par ici.
class Contexte {
public:
    Contexte(std::vector<Evenement> histoire, std::string file) : histoire_(std::move(histoire)), file_(std::move(file)) {
        if (histoire_.empty() || histoire_[0].genre != COMMENCE) throw Divergence("l'histoire n'a pas de début");
        for (const auto& e : histoire_)
            if (e.genre == ACTIVITE || e.genre == MINUTEUR || e.genre == MARQUE || e.genre == TERMINE) ordres_.push_back(&e);
    }
    const std::string& ident() const { return histoire_[0].nom; }
    json entree() const { return json::parse(histoire_[0].texte); }
    std::string etape;

    json activite(const std::string& type, const json& entree, const Reprise& r = {}) {
        auto nom = std::format("{}-{}", rang_ + 1, type);
        auto reprise = proto::Ecrit{}.message(1, proto::duree(200ms)).nombre(4, r.essais);
        if (r.attente_max > 0ms) reprise.message(3, proto::duree(r.attente_max));
        auto details = proto::Ecrit{}.texte(1, nom).message(2, proto::Ecrit{}.texte(1, type)).message(4, proto::Ecrit{}.texte(1, file_));
        details.message(6, proto::json(entree.dump())).message(9, proto::duree(r.delai)).message(11, reprise);
        const auto* ordre = demander(ACTIVITE, nom, proto::Ecrit{}.nombre(1, 1).message(2, details));
        const auto* reponse = ordre ? reponse_a(ordre->id) : nullptr;
        if (!reponse) throw Suspendu{};
        if (reponse->genre != REUSSITE) throw Echec(reponse->texte);
        return json::parse(reponse->texte);
    }

    /// Attend un message, avec une limite de temps. Le plus ancien des deux événements gagne, à chaque relecture.
    std::optional<json> attendre(std::string_view message, std::chrono::milliseconds limite) {
        auto nom = std::format("{}-limite", rang_ + 1);
        const auto* ordre = demander(MINUTEUR, nom, proto::Ecrit{}.nombre(1, 3).message(3, proto::Ecrit{}.texte(1, nom).message(2, proto::duree(limite))));
        const auto* sonnerie = ordre ? reponse_a(ordre->id) : nullptr;
        for (const auto& e : histoire_) {
            if (&e == sonnerie) return std::nullopt;
            if (e.genre == MESSAGE && e.nom == message) return json::parse(e.texte);
        }
        throw Suspendu{};
    }

    /// Vrai pour une exécution qui arrive ici pour la première fois. Faux si elle est déjà passée, avec l'ancien code.
    bool rustine(const std::string& nom) {
        if (rang_ < ordres_.size() && (ordres_[rang_]->genre != MARQUE || ordres_[rang_]->nom != nom)) return false;
        demander(MARQUE, nom, proto::Ecrit{}.nombre(1, 9).message(10, proto::Ecrit{}.texte(1, nom)));
        return true;
    }

    void conclure(const json& resultat) {
        demander(TERMINE, "", proto::Ecrit{}.nombre(1, 4).message(4, proto::Ecrit{}.message(1, proto::json(resultat.dump()))));
    }

    /// Les demandes nouvelles. Si l'histoire en contient d'autres, que le code ne fait plus, c'est une divergence.
    const std::vector<proto::Ecrit>& nouvelles() const {
        if (rang_ < ordres_.size()) throw Divergence(std::format("événement {} : le code ne le demande plus", ordres_[rang_]->id));
        return nouvelles_;
    }

private:
    /// Compare la demande à l'histoire. Rend l'événement déjà écrit, ou rien si la demande est nouvelle.
    const Evenement* demander(int genre, const std::string& nom, const proto::Ecrit& ordre) {
        if (rang_ >= ordres_.size()) {
            ++rang_;
            nouvelles_.push_back(ordre);
            return nullptr;
        }
        const auto* e = ordres_[rang_++];
        if (e->genre != genre || e->nom != nom)
            throw Divergence(std::format("événement {} : l'histoire dit {} {}, le code demande {} {}", e->id, type_de(e->genre), e->nom, type_de(genre), nom));
        return e;
    }
    const Evenement* reponse_a(long id) const {
        for (const auto& e : histoire_) if (e.lien == id) return &e;
        return nullptr;
    }

    std::vector<Evenement> histoire_;
    std::vector<const Evenement*> ordres_;                // Ce que le code a demandé, dans l'ordre.
    std::size_t rang_ = 0;
    std::string file_;
    std::vector<proto::Ecrit> nouvelles_;
};

using Workflow = std::function<json(Contexte&)>;

/// Déroule le workflow aussi loin que l'histoire le permet.
inline void derouler(Contexte& ctx, const Workflow& workflow) {
    try {
        ctx.conclure(workflow(ctx));
    } catch (const Suspendu&) {
    }
}

// ---- L'ouvrier ----

struct Definitif : std::runtime_error { using runtime_error::runtime_error; };   // Inutile de réessayer.
using Activite = std::function<json(const json&)>;

class Ouvrier {
public:
    Ouvrier(std::string adresse, std::string file, std::string type, Workflow workflow, std::map<std::string, Activite> activites)
        : adresse_(std::move(adresse)), file_(std::move(file)), type_(std::move(type)), workflow_(std::move(workflow)), activites_(std::move(activites)) {}

    /// Demande du travail, sans fin. Le serveur garde la demande ouverte jusqu'à une minute.
    void tourner(bool decisions) const {
        proto::Canal canal(adresse_);
        auto demande = proto::Ecrit{}.texte(1, "default").message(2, proto::Ecrit{}.texte(1, file_)).texte(3, "ouvrier-cpp");
        while (true) try {
            auto recu = canal.appeler(decisions ? "PollWorkflowTaskQueue" : "PollActivityTaskQueue", demande);
            proto::Lu tache(recu);
            if (tache.texte(1).empty()) continue;         // Une minute sans travail : on redemande.
            decisions ? decider(canal, tache) : agir(canal, tache);
        } catch (const std::exception& e) {
            std::fprintf(stderr, "%s\n", e.what());       // Serveur absent, ou tâche déjà reprise par un autre.
            std::this_thread::sleep_for(500ms);
        }
    }

private:
    void decider(proto::Canal& canal, const proto::Lu& tache) const {
        const auto jeton = tache.texte(1), question = tache.texte(10);
        std::string etape;
        std::vector<proto::Ecrit> ordres;
        try {
            if (proto::Lu(tache.texte(3)).texte(1) != type_) throw Divergence("workflow inconnu");
            if (!tache.texte(9).empty()) throw Divergence("histoire en plusieurs pages : ce petit moteur ne les lit pas");
            Contexte ctx(lire(tache.texte(8)), file_);
            derouler(ctx, workflow_);
            ordres = ctx.nouvelles();
            etape = ctx.etape;
        } catch (const std::exception& e) {               // L'exécution n'échoue pas : elle attend un code corrigé.
            if (!question.empty()) return repondre(canal, jeton, 2, "", e.what());
            canal.appeler("RespondWorkflowTaskFailed", proto::Ecrit{}.texte(1, jeton).nombre(2, 24).message(3, proto::Ecrit{}.texte(1, e.what())).texte(6, "default"));
            throw;
        }
        if (!question.empty()) return repondre(canal, jeton, 1, etape, "");
        auto rendu = proto::Ecrit{}.texte(1, jeton).texte(9, "default");
        for (const auto& o : ordres) rendu.message(2, o);
        for (auto q : tache.tous(14))                     // Des questions peuvent voyager avec une tâche.
            rendu.message(8, proto::Ecrit{}.texte(1, proto::Lu(q).texte(1)).message(2, proto::Ecrit{}.nombre(1, 1).message(2, proto::json(json(etape).dump()))));
        canal.appeler("RespondWorkflowTaskCompleted", rendu);
    }

    static void repondre(proto::Canal& canal, std::string_view jeton, int issue, const std::string& etape, std::string_view erreur) {
        canal.appeler("RespondQueryTaskCompleted", proto::Ecrit{}.texte(1, jeton).nombre(2, issue).message(3, proto::json(json(etape).dump())).texte(4, erreur).texte(6, "default"));
    }

    void agir(proto::Canal& canal, const proto::Lu& tache) const {
        auto echouer = [&](const char* raison, bool definitif) {
            auto cause = proto::Ecrit{}.texte(1, raison).message(5, proto::Ecrit{}.nombre(2, definitif));
            canal.appeler("RespondActivityTaskFailed", proto::Ecrit{}.texte(1, tache.texte(1)).message(2, cause).texte(4, "default"));
        };
        json resultat;
        try {
            resultat = activites_.at(std::string(proto::Lu(tache.texte(5)).texte(1)))(json::parse(proto::lire_json(tache.texte(8))));
        } catch (const Definitif& e) {
            return echouer(e.what(), true);
        } catch (const std::exception& e) {
            return echouer(e.what(), false);
        }
        canal.appeler("RespondActivityTaskCompleted", proto::Ecrit{}.texte(1, tache.texte(1)).message(2, proto::json(resultat.dump())).texte(4, "default"));
    }

    std::string adresse_, file_, type_;
    Workflow workflow_;
    std::map<std::string, Activite> activites_;
};

}  // namespace moteur
