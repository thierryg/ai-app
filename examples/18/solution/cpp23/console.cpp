// Console d'un agent : le flux AG-UI 1.0, les accords, et le registre des décisions. Usage : console PORT
#include "fil.hpp"
#include "http.hpp"

#include <ranges>

constexpr int TOURS_MAX = 8;
constexpr std::size_t CORPS_MAX = 200'000;
constexpr auto CONSIGNE = "Vous aidez l'équipe d'exploitation. Lisez avant de proposer. Appelez les outils pour agir : une personne "
                          "donnera son accord si nécessaire. Un refus est définitif : ne reproposez pas la même action. Répondez en deux phrases.";

std::string reglage(const char* nom, const std::string& defaut = "") {
    const char* v = std::getenv(nom);
    return v && *v ? v : defaut;
}

bool identifiant_correct(const std::string& texte) {
    return !texte.empty() && texte.size() <= 64 && std::ranges::all_of(texte, [](unsigned char c) { return (c < 128 && std::isalnum(c)) || c == '-' || c == '_'; });
}

std::size_t lettres(const std::string& texte) { return static_cast<std::size_t>(std::ranges::count_if(texte, [](char c) { return (c & 0xc0) != 0x80; })); }

/// Coupe après n lettres, sans jamais couper une lettre en deux.
std::string tronquer(const std::string& texte, std::size_t n) {
    std::size_t i = 0;
    for (; i < texte.size() && (n || (texte[i] & 0xc0) == 0x80); ++i) n -= (texte[i] & 0xc0) != 0x80;
    return texte.substr(0, i);
}

std::string rogner(std::string texte) {
    texte.erase(texte.find_last_not_of(" \t\r\n") + 1);
    return texte.erase(0, texte.find_first_not_of(" \t\r\n"));
}

struct Decision {
    bool accord;
    json arguments;
    std::string motif, empreinte;
};

class Console {
    const std::filesystem::path dossier = reglage("DOSSIER"), page = reglage("PAGE");
    const Monde monde{reglage("MONDE_URL")};
    Registre registre{dossier / "audit.jsonl"};
    const json jetons = json::parse(reglage("JETONS", "{}"));
    const long long delai_ms = std::llround(std::stod(reglage("DELAI_ACCORD", "900")) * 1000), seuil = std::stoll(reglage("SEUIL", "0"));
    std::mutex verrou;                                           // Protège « fils ». Chaque fil a son propre verrou.
    std::map<std::string, std::shared_ptr<Fil>> fils;

    static void exiger(const json& qui, const std::string& droit) {
        if (!std::ranges::contains(qui.at("droits"), json(droit))) throw Refus(403, "droit nécessaire : " + droit);
    }

    std::shared_ptr<Fil> fil(const std::string& ident, bool creer = false) {
        if (!identifiant_correct(ident)) throw Refus(400, "threadId : lettres, chiffres, - et _, 64 au plus");    // Il devient un nom de fichier.
        const std::scoped_lock garde(verrou);
        auto& f = fils[ident];
        if (!f) {
            const auto fichier = dossier / (ident + ".json");
            if (!creer && !std::filesystem::exists(fichier)) {
                fils.erase(ident);
                throw Refus(404, "conversation inconnue");
            }
            f = std::make_shared<Fil>(ident, fichier);
        }
        return f;
    }

    // ---------------- Recevoir une demande ----------------

    /// Vérifie tout, puis lance l'exécution. Rend le fil à suivre.
    std::shared_ptr<Fil> demander(const json& entree, const json& qui) {
        const auto messages = champ(entree, "messages"), resume = champ(entree, "resume");
        const auto run = chaine(entree, "runId");
        if (!messages.is_array() || !identifiant_correct(run)) throw Refus(400, "threadId, runId et messages sont obligatoires");
        if (!resume.is_null() && (!resume.is_array() || !std::ranges::all_of(resume, &json::is_object))) throw Refus(400, "resume : une liste d'objets");
        const bool reprendre = !resume.empty();
        exiger(qui, reprendre ? "approuver" : "demander");
        const auto f = fil(chaine(entree, "threadId"), true);
        const std::scoped_lock garde(f->verrou);                 // Un seul des deux clics passera cette porte.
        std::string question;
        std::vector<Decision> decisions;
        if (reprendre) {
            if (resume == f->reprise) return f;                  // Le même envoi, une seconde fois : on montre l'exécution déjà lancée.
            if (f->actif || f->attente.empty()) throw Refus(409, "rien à décider : une décision a déjà été prise");
            decisions = lire_decisions(f->attente, resume);
            f->reprise = resume;
        } else {
            if (f->actif || !f->attente.empty()) throw Refus(409, f->actif ? "une exécution est en cours" : "une décision est attendue");
            question = derniere_question(messages);
        }
        f->actif = true;
        f->arret = {};
        f->execution = std::make_shared<Execution>();
        f->entree = f->sortie = 0;
        f->par = qui.at("nom");
        std::thread([=, this] { derouler(*f, run, question, decisions); }).detach();
        return f;
    }

    /// Le client envoie tout l'historique. On n'en croit que la dernière phrase : le reste est déjà chez nous.
    static std::string derniere_question(const json& messages) {
        const auto dernier = messages.empty() ? json() : messages.back();
        const auto texte = rogner(chaine(dernier, "content"));
        if (chaine(dernier, "role") != "user" || texte.empty() || lettres(texte) > 4000) throw Refus(400, "le dernier message doit être une question, 4000 caractères au plus");
        return texte;
    }

    static std::vector<Decision> lire_decisions(const json& attente, const json& resume) {
        std::map<std::string, json> connues;
        for (const auto& r : resume) connues[chaine(r, "interruptId")] = r;
        for (const auto& a : attente)
            if (!connues.contains(a.at("id"))) throw Refus(422, "sans réponse : " + chaine(a, "id"));
        std::vector<Decision> decisions;
        for (const auto& a : attente) {
            const auto& r = connues[a.at("id")];
            if (chaine(r, "status") == "cancelled") {
                decisions.push_back({false, a.at("arguments"), "abandon", ""});
                continue;
            }
            if (maintenant() >= a.at("expire")) throw Refus(410, "cette demande a expiré : abandonnez-la");
            const auto corps = champ(r, "payload");
            if (chaine(r, "status") != "resolved" || !champ(corps, "approved").is_boolean() || (corps.contains("motif") && !corps["motif"].is_string()) || (corps.contains("editedArgs") && !corps["editedArgs"].is_object()))
                throw Refus(422, "réponse attendue : approved, et selon le cas empreinte, motif, editedArgs");
            const bool accord = corps["approved"];
            if (accord && !champ(corps, "empreinte").is_string()) throw Refus(422, "un accord porte l'empreinte de l'aperçu affiché");
            decisions.push_back({accord, corps.value("editedArgs", a.at("arguments")), tronquer(chaine(corps, "motif"), 300), chaine(corps, "empreinte")});
        }
        return decisions;
    }

    // ---------------- Dérouler une exécution ----------------

    void derouler(Fil& f, const std::string& run, const std::string& question, const std::vector<Decision>& decisions) {
        if (!question.empty()) f.messages.push_back({{"id", identifiant()}, {"role", "user"}, {"content", question}});
        f.emettre("RUN_STARTED", {{"threadId", f.ident}, {"runId", run}, {"protocolVersion", "1.0"}});
        f.emettre("MESSAGES_SNAPSHOT", {{"messages", f.messages}});
        f.emettre("STATE_SNAPSHOT", {{"snapshot", f.etat}});
        const auto finir = [&](const json& issue) {
            const json usage{{"inputTokens", f.entree}, {"outputTokens", f.sortie}, {"totalTokens", f.entree + f.sortie}};
            f.emettre("RUN_FINISHED", {{"threadId", f.ident}, {"runId", run}, {"outcome", issue}, {"usage", json::array({usage})}});
        };
        const auto echouer = [&](const std::string& message, const std::string& journal) {    // Rien ne doit laisser la page attendre pour toujours.
            while (f.fermer()) {}
            f.solder();
            if (f.arret.stop_requested()) return finir({{"type", "cancelled"}});
            std::cerr << "exécution en échec : " << journal << std::endl;
            f.emettre("RUN_ERROR", {{"message", message}, {"code", "execution"}});
        };
        try {
            f.attente = boucler(f, decisions);
            json demandes = json::array();
            for (const auto& a : f.attente) demandes.push_back(interruption(a));
            finir(demandes.empty() ? json{{"type", "success"}} : json{{"type", "interrupt"}, {"interrupts", demandes}});
        } catch (const Refus& e) {
            echouer(e.what(), e.what());
        } catch (const std::exception& e) {
            echouer("le modèle ou un outil ne répond pas", e.what());
        } catch (const Annule&) {
            echouer("annulé", "annulé");
        }
        f.ranger();
    }

    json boucler(Fil& f, const std::vector<Decision>& decisions) {
        if (!decisions.empty())
            if (const auto encore = appliquer_tout(f, decisions); !encore.empty()) return encore;
        for (int tour = 0; tour < TOURS_MAX; ++tour) {
            f.modifier("replace", "tour", f.etat["tour"].get<int>() + 1);
            f.ouvrir("STEP_STARTED", "STEP_FINISHED", {{"stepName", "réflexion"}});
            const auto appels = interroger(f);
            f.fermer();
            if (appels.empty()) return json::array();
            f.ouvrir("STEP_STARTED", "STEP_FINISHED", {{"stepName", "outils"}});
            json attente = json::array();
            for (const auto& appel : appels)
                if (const auto a = traiter(f, appel)) attente.push_back(*a);
            f.fermer();
            if (!attente.empty()) return attente;
        }
        throw Refus(500, std::format("arrêt après {} tours", TOURS_MAX));
    }

    json appliquer_tout(Fil& f, const std::vector<Decision>& decisions) {
        const auto attente = f.attente;
        for (std::size_t i = 0; i < decisions.size(); ++i) {     // D'abord écrire toutes les décisions. Ensuite agir.
            const auto& [accord, arguments, motif, _] = decisions[i];
            registre.noter({{"genre", "décision"}, {"fil", f.ident}, {"appel", attente[i]["appel"]}, {"outil", attente[i]["outil"]}, {"propose", attente[i]["arguments"]}, {"arguments", arguments},
                            {"accord", accord}, {"motif", motif}, {"par", f.par}, {"vu", attente[i]["apercu"]["resume"]}});
        }
        f.ouvrir("STEP_STARTED", "STEP_FINISHED", {{"stepName", "décisions"}});
        json encore = json::array();
        bool refusee = false;
        for (std::size_t i = 0; i < decisions.size(); ++i) {     // Dans l'ordre voulu par l'agent : la suite dépend peut-être du début.
            const auto a = refusee && decisions[i].accord ? std::optional(redemander(attente[i], "Une action prévue juste avant a été refusée. ")) : appliquer(f, attente[i], decisions[i]);
            if (a) encore.push_back(*a);
            refusee = refusee || !decisions[i].accord;
        }
        f.fermer();
        return encore;
    }

    /// Lit, agit selon la règle, ou rend une demande d'accord.
    std::optional<json> traiter(Fil& f, const json& appel) {
        f.verifier_arret();
        const auto nom = appel["function"]["name"].get<std::string>(), id = appel["id"].get<std::string>();
        const auto echouer = [&](const std::string& raison) { f.rendre(id, {{"erreur", raison}}); return std::nullopt; };
        const auto arguments = json::parse(appel["function"]["arguments"].get<std::string>(), nullptr, false);
        if (!arguments.is_object()) return echouer("arguments illisibles");
        const auto effet = monde.effet.find(nom);
        if (effet == monde.effet.end()) return echouer("outil inconnu");
        if (!effet->second) {
            std::string lecture = nom;
            for (const auto& valeur : arguments) lecture += " " + (valeur.is_string() ? valeur.get<std::string>() : valeur.dump());
            f.modifier("add", "lectures", lecture);
            f.rendre(id, monde.poster("/outils/" + nom, arguments).second);
            return std::nullopt;
        }
        json apercu;
        std::string marque;
        try {
            std::tie(apercu, marque) = monde.apercu(nom, arguments);
        } catch (const Refus& e) {
            return echouer(e.what());
        }
        const json a{{"appel", id}, {"outil", nom}, {"arguments", arguments}, {"apercu", apercu}, {"empreinte", marque}};
        if (apercu.at("reversible") == true && apercu.at("touches") <= seuil) {
            registre.noter({{"genre", "décision"}, {"fil", f.ident}, {"appel", id}, {"outil", nom}, {"propose", arguments}, {"arguments", arguments}, {"accord", true},
                            {"motif", "réversible, personne n'est touché"}, {"par", "règle"}, {"vu", apercu["resume"]}});
            return agir(f, a, arguments, apercu);
        }
        return redemander(a, "");
    }

    json redemander(json a, const std::string& prevenir) const {
        a["id"] = identifiant();
        a["expire"] = maintenant() + delai_ms;
        a["prevenir"] = prevenir;
        return a;
    }
    json redemander(json a, const json& arguments, const json& apercu, const std::string& marque) const {
        a["arguments"] = arguments;
        a["apercu"] = apercu;
        a["empreinte"] = marque;
        return redemander(std::move(a), "La situation a changé. ");
    }

    static json interruption(const json& a) {
        const json schema{{"type", "object"}, {"required", json::array({"approved"})}, {"properties", {{"approved", {{"type", "boolean"}}}, {"empreinte", {{"type", "string"}}}, {"motif", {{"type", "string"}}}, {"editedArgs", {{"type", "object"}}}}}};
        const auto& vu = a.at("apercu");
        return {{"id", a["id"]}, {"reason", "tool_call"}, {"message", chaine(a, "prevenir") + chaine(vu, "resume")}, {"toolCallId", a["appel"]}, {"responseSchema", schema}, {"expiresAt", iso(a["expire"])},
                {"metadata", {{"ag-ui:tool-execution", "server"}, {"outil", a["outil"]}, {"arguments", a["arguments"]}, {"touches", vu["touches"]}, {"reversible", vu["reversible"]}, {"empreinte", a["empreinte"]}}}};
    }

    std::optional<json> appliquer(Fil& f, const json& a, const Decision& d) {
        f.verifier_arret();
        if (!d.accord) {
            f.modifier("add", "actions", {{"outil", a["outil"]}, {"issue", "refusée"}});
            f.rendre(a["appel"], {{"refuse_par", f.par}, {"motif", d.motif}, {"conseil", "Rien n'a été fait. Ne reproposez pas cette action."}});
            return std::nullopt;
        }
        json apercu;
        std::string actuelle;
        try {
            std::tie(apercu, actuelle) = monde.apercu(a["outil"], d.arguments);
        } catch (const Refus& e) {
            return redemander(a, std::format("Modification impossible : {}. ", e.what()));
        }
        if (actuelle != d.empreinte) return redemander(a, d.arguments, apercu, actuelle);    // La personne a dit oui à autre chose que ce qui se passerait.
        return agir(f, a, d.arguments, apercu);
    }

    std::optional<json> agir(Fil& f, const json& a, const json& arguments, const json& apercu) {
        const json action{{"outil", a["outil"]}, {"arguments", arguments}, {"version", apercu.at("version")}};
        long code = 0;
        json resultat;
        for (int essai = 1; !code; ++essai) {                    // Réponse perdue : la même clé rend la même réponse, sans agir deux fois.
            try {
                std::tie(code, resultat) = monde.poster("/actions", action, a["appel"]);
            } catch (const std::exception&) {
                if (essai < 2) continue;
                registre.noter({{"genre", "inconnu"}, {"fil", f.ident}, {"appel", a["appel"]}, {"outil", a["outil"]}});
                throw Refus(502, chaine(a, "outil") + " : résultat inconnu, vérifiez avant de recommencer");
            }
        }
        if (code == 409) {
            const auto [nouvel, marque] = monde.apercu(a["outil"], arguments);
            return redemander(a, arguments, nouvel, marque);
        }
        registre.noter({{"genre", "résultat"}, {"fil", f.ident}, {"appel", a["appel"]}, {"outil", a["outil"]}, {"resultat", resultat}});
        f.modifier("add", "actions", {{"outil", a["outil"]}, {"issue", code == 200 ? "faite" : "en échec"}});
        if (arguments != a["arguments"]) resultat["modifie_par_la_personne"] = arguments;
        f.rendre(a["appel"], resultat);
        return std::nullopt;
    }

    // ---------------- Parler au modèle ----------------

    json corps(const json& messages) const {
        json tous = json::array({{{"role", "system"}, {"content", CONSIGNE}}});
        for (const auto& m : messages) {
            json x{{"role", m["role"]}, {"content", m["content"]}};
            if (m.contains("toolCallId")) x["tool_call_id"] = m["toolCallId"];
            if (m.contains("toolCalls")) x["tool_calls"] = m["toolCalls"];
            tous.push_back(x);
        }
        return {{"model", reglage("LLM_MODEL", "modele")}, {"temperature", 0}, {"stream", true}, {"stream_options", {{"include_usage", true}}}, {"tools", monde.outils}, {"messages", tous}};
    }

    /// Ce que l'on assemble pendant qu'une réponse arrive.
    struct Reponse {
        const std::string ident = identifiant();
        std::string texte, reste;
        json appels = json::array();
        std::map<int, std::size_t> rangs;                        // Le numéro donné par le modèle, et la place dans notre liste.
        bool finie = false;
    };

    static void lire_morceau(Fil& f, Reponse& r, const json& m) {
        if (const auto u = champ(m, "usage"); u.is_object()) {
            f.entree += u.at("prompt_tokens").get<long long>();
            f.sortie += u.at("completion_tokens").get<long long>();
        }
        const auto choix = champ(m, "choices");
        const auto delta = choix.is_array() && !choix.empty() ? champ(choix[0], "delta") : json();
        if (const auto bout = chaine(delta, "content"); !bout.empty()) {
            if (r.texte.empty()) f.ouvrir("TEXT_MESSAGE_START", "TEXT_MESSAGE_END", {{"messageId", r.ident}, {"role", "assistant"}});
            r.texte += bout;
            f.emettre("TEXT_MESSAGE_CONTENT", {{"messageId", r.ident}, {"delta", bout}});
        }
        for (const auto& partie : champ(delta, "tool_calls")) {
            const auto fonction = champ(partie, "function");
            const auto [rang, nouveau] = r.rangs.try_emplace(partie.at("index"), r.appels.size());
            if (nouveau) {
                if (!r.texte.empty() || !r.appels.empty()) f.fermer();    // On ferme ce qui précède avant d'ouvrir autre chose.
                r.appels.push_back({{"id", identifiant()}, {"type", "function"}, {"function", {{"name", chaine(fonction, "name")}, {"arguments", ""}}}});
                f.ouvrir("TOOL_CALL_START", "TOOL_CALL_END", {{"toolCallId", r.appels.back()["id"]}, {"toolCallName", chaine(fonction, "name")}, {"parentMessageId", r.ident}});
            }
            if (const auto bout = chaine(fonction, "arguments"); !bout.empty()) {
                auto& appel = r.appels[rang->second];
                appel["function"]["arguments"] = chaine(appel["function"], "arguments") + bout;
                f.emettre("TOOL_CALL_ARGS", {{"toolCallId", appel["id"]}, {"delta", bout}});
            }
        }
    }

    /// Relaie la réponse morceau par morceau. Rend les appels d'outils complets.
    json interroger(Fil& f) const {
        Reponse r;
        const auto demande = corps(f.messages);
        const Appel_http appel{.url = reglage("LLM_BASE_URL") + "/chat/completions", .corps = &demande, .entetes = {"Authorization: Bearer " + reglage("LLM_API_KEY")}, .secondes = 120, .flux = true, .arret = f.arret.get_token()};
        std::string panne;
        try {
            const long code = appel.lancer([&](std::string_view octets) {
                r.reste += octets;                               // Un paquet peut couper une ligne en deux : on la recolle.
                for (std::size_t fin; !r.finie && (fin = r.reste.find('\n')) != std::string::npos; r.reste.erase(0, fin + 1)) {
                    const auto ligne = rogner(r.reste.substr(0, fin));
                    if (ligne.starts_with("data:") && !(r.finie = rogner(ligne.substr(5)) == "[DONE]")) lire_morceau(f, r, json::parse(ligne.substr(5)));
                }
                return !f.arret.stop_requested();
            });
            if (code != 200) panne = std::format("modèle : code {}", code);
        } catch (const std::exception& e) {
            panne = e.what();
        }
        const bool complet = r.finie && !f.arret.stop_requested();
        if (complet && (!r.texte.empty() || !r.appels.empty())) f.fermer();
        if (!complet) r.appels = json::array();                  // Un appel coupé en deux ne sera jamais exécuté. Un texte coupé reste dans la conversation.
        if (!r.texte.empty() || !r.appels.empty()) {
            f.messages.push_back({{"id", r.ident}, {"role", "assistant"}, {"content", r.texte}});
            if (!r.appels.empty()) f.messages.back()["toolCalls"] = r.appels;
        }
        f.verifier_arret();
        if (!complet) throw std::runtime_error(panne.empty() ? "réponse du modèle coupée" : panne);
        return r.appels;
    }

    // ---------------- HTTP ----------------

    static void rendre(const http::Requete& r, int code, const std::string& corps, const std::string& genre = "application/json") {
        r.repondre(code, corps, {{"X-Content-Type-Options", "nosniff"}, {"Content-Security-Policy", "default-src 'self'; style-src 'unsafe-inline'; frame-ancestors 'none'"}}, genre);
    }
    static std::string contenu(const std::filesystem::path& chemin) {
        std::ifstream f(chemin, std::ios::binary);
        return {std::istreambuf_iterator<char>(f), {}};
    }

    void diffuser(const http::Requete& r, const std::shared_ptr<Fil>& f) const {
        std::shared_ptr<Execution> execution;
        {
            const std::scoped_lock garde(f->verrou);
            execution = f->execution;                            // Cette exécution-là, même si une autre commence ensuite.
        }
        if (r.commencer_flux({{"X-Accel-Buffering", "no"}})) execution->diffuser([&](const std::string& morceau) { return r.prise.envoyer(morceau); });
    }

    void router(const http::Requete& r) {
        static const std::map<std::string, std::pair<std::string, std::string>> FICHIERS{{"/", {"page.html", "text/html; charset=utf-8"}}, {"/page.mjs", {"page.mjs", "text/javascript"}}, {"/vue.mjs", {"vue.mjs", "text/javascript"}}};
        const auto route = r.methode + " " + r.chemin;
        if (const auto f = FICHIERS.find(r.chemin); r.methode == "GET" && !page.empty() && f != FICHIERS.end()) return rendre(r, 200, contenu(page / f->second.first), f->second.second);
        if (route == "GET /sante") return rendre(r, 200, R"({"etat":"ok"})");
        json corps;
        if (r.methode == "POST") {
            if (!r.corps) throw Refus(413, std::format("corps absent ou supérieur à {} octets", CORPS_MAX));
            if (!r.corps->empty()) corps = json::parse(*r.corps, nullptr, false);
            if (corps.is_discarded()) throw Refus(400, "JSON illisible");
        }
        const auto autorisation = r.entete("authorization");
        const auto qui = champ(jetons, autorisation.starts_with("Bearer ") ? autorisation.substr(7) : autorisation);
        if (!qui.is_object()) throw Refus(401, "jeton absent ou inconnu");
        exiger(qui, "lire");
        if (route == "GET /audit") return rendre(r, 200, contenu(registre.chemin), "application/x-ndjson");
        if (route == "POST /agent") return diffuser(r, demander(corps, qui));
        if (route == "POST /apercu") {
            exiger(qui, "approuver");
            const auto outil = monde.effet.find(chaine(corps, "outil"));
            if (!champ(corps, "arguments").is_object() || outil == monde.effet.end() || !outil->second) throw Refus(400, "attendu : outil, arguments");
            auto [vu, marque] = monde.apercu(outil->first, corps["arguments"]);
            vu["empreinte"] = marque;
            return rendre(r, 200, vu.dump());
        }
        auto ident = r.chemin.starts_with("/fils/") ? r.chemin.substr(6) : "/";
        if (r.methode == "GET" && !ident.contains('/')) return diffuser(r, fil(ident));
        if (r.methode != "POST" || !ident.ends_with("/annuler")) throw Refus(404, "adresse inconnue");
        exiger(qui, "demander");
        fil(ident.substr(0, ident.size() - 8))->annuler();
        rendre(r, 202, R"({"etat":"arrêt demandé"})");
    }

public:
    void traiter(const http::Requete& r) {
        try {
            router(r);
        } catch (const Refus& e) {
            rendre(r, e.code, json{{"erreur", e.what()}}.dump());
        } catch (const std::exception&) {
            rendre(r, 502, R"({"erreur":"un service ne répond pas"})");
        }
    }
};

int main(int n, char** a) {
    if (n != 2) {
        std::println(stderr, "Usage : console PORT");
        return 1;
    }
    curl_global_init(CURL_GLOBAL_DEFAULT);
    try {
        std::filesystem::create_directories(reglage("DOSSIER"));
        Console console;
        const int port = std::stoi(a[1]);
        http::servir(reglage("ADRESSE", "127.0.0.1"), port, CORPS_MAX, [&] { std::cout << "console prête sur le port " << port << std::endl; }, [&](const http::Requete& r) { console.traiter(r); });
    } catch (const std::exception& e) {
        std::println(stderr, "démarrage impossible : {}", e.what());
    }
    return 1;
}
