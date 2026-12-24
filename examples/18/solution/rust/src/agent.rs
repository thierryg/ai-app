//! L'agent : recevoir une demande, dialoguer avec le modèle, demander l'accord, agir.
use crate::fil::{Appel, Demande, Execution, Fil, Fonction, Message, Travail};
use crate::monde::{canon, identifiant, iso, maintenant};
use crate::{Arret, Console, Personne, VERSION, identifiant_correct, prendre, refus};
use serde::Deserialize;
use serde_json::{Value, json};
use std::collections::HashMap;
use std::io::{BufRead, BufReader};
use std::mem;
use std::sync::Arc;
use std::sync::atomic::Ordering;
use std::thread;
use std::time::Duration;

const TOURS_MAX: usize = 8;
const CONSIGNE: &str = "Vous aidez l'équipe d'exploitation. Lisez avant de proposer. Appelez les outils pour agir : une personne \
    donnera son accord si nécessaire. Un refus est définitif : ne reproposez pas la même action. Répondez en deux phrases.";

/// Une réponse à une demande d'accord. Un accord sans empreinte ne peut pas s'écrire.
enum Decision { Oui { arguments: Value, motif: String, empreinte: String }, Non { arguments: Value, motif: String } }

/// Le client envoie tout l'historique. On n'en croit que la dernière phrase : le reste est déjà chez nous.
fn derniere_question(messages: &[Value]) -> Result<String, Arret> {
    let question = messages.last().filter(|m| m["role"] == "user").and_then(|m| m["content"].as_str()).map(str::trim).filter(|t| (1..=4000).contains(&t.chars().count()));
    question.map_or_else(|| refus(400, "le dernier message doit être une question, 4000 caractères au plus"), |q| Ok(q.into()))
}

fn lire_decision(a: &Demande, r: &Value) -> Result<Decision, Arret> {
    if r["status"] == "cancelled" {
        return Ok(Decision::Non { arguments: a.arguments.clone(), motif: "abandon".into() });
    }
    if maintenant() >= a.expire {
        return refus(410, "cette demande a expiré : abandonnez-la");
    }
    let corps = &r["payload"];
    let (motif, arguments) = (corps.get("motif").map_or(Some(""), Value::as_str), corps.get("editedArgs").unwrap_or(&a.arguments));
    let (Some(accord), Some(motif), true, true) = (corps["approved"].as_bool(), motif, arguments.is_object(), r["status"] == "resolved") else {
        return refus(422, "réponse attendue : approved, et selon le cas empreinte, motif, editedArgs");
    };
    let (arguments, motif) = (arguments.clone(), motif.chars().take(300).collect());
    match (accord, corps["empreinte"].as_str()) {
        (false, _) => Ok(Decision::Non { arguments, motif }),
        (true, Some(e)) => Ok(Decision::Oui { arguments, motif, empreinte: e.into() }),
        (true, None) => refus(422, "un accord porte l'empreinte de l'aperçu affiché"),
    }
}

/// Une décision par demande en attente, dans le même ordre.
fn lire_decisions(attente: &[Demande], reprise: &[Value]) -> Result<Vec<Decision>, Arret> {
    let reponse = |a: &Demande| reprise.iter().rfind(|r| r["interruptId"] == a.id.as_str());
    let manquantes: Vec<&str> = attente.iter().filter(|a| reponse(a).is_none()).map(|a| a.id.as_str()).collect();
    if !manquantes.is_empty() {
        return refus(422, format!("sans réponse : {}", manquantes.join(", ")));
    }
    attente.iter().filter_map(|a| Some(lire_decision(a, reponse(a)?))).collect()
}

fn interruption(a: &Demande) -> Value {
    json!({"id": a.id, "reason": "tool_call", "message": format!("{}{}", a.prevenir, a.apercu["resume"].as_str().unwrap_or("")), "toolCallId": a.appel, "expiresAt": iso(a.expire),
           "responseSchema": {"type": "object", "required": ["approved"], "properties": {"approved": {"type": "boolean"}, "empreinte": {"type": "string"}, "motif": {"type": "string"}, "editedArgs": {"type": "object"}}},
           "metadata": {"ag-ui:tool-execution": "server", "outil": a.outil, "arguments": a.arguments, "touches": a.apercu["touches"], "reversible": a.apercu["reversible"], "empreinte": a.empreinte}})
}

#[derive(Deserialize)]
struct Usage { prompt_tokens: i64, completion_tokens: i64 }
#[derive(Deserialize, Default)]
struct BoutFonction { #[serde(default)] name: String, #[serde(default)] arguments: String }
#[derive(Deserialize)]
struct BoutAppel { index: usize, #[serde(default)] function: BoutFonction }
#[derive(Deserialize, Default)]
struct Delta { content: Option<String>, tool_calls: Option<Vec<BoutAppel>> }
#[derive(Deserialize)]
struct Choix { #[serde(default)] delta: Delta }
#[derive(Deserialize)]
struct Morceau { usage: Option<Usage>, #[serde(default)] choices: Vec<Choix> }

impl Console {
    /// Vérifie tout, puis lance l'exécution. Rend le fil à suivre.
    pub fn demander(self: &Arc<Self>, entree: &Value, qui: &Personne) -> Result<Arc<Fil>, Arret> {
        let (Some(messages), Some(run)) = (entree["messages"].as_array(), entree["runId"].as_str().filter(|r| identifiant_correct(r))) else {
            return refus(400, "threadId, runId et messages sont obligatoires");
        };
        let vide = Vec::new();
        let reprise = if entree["resume"].is_null() { &vide } else { entree["resume"].as_array().filter(|l| l.iter().all(Value::is_object)).map_or_else(|| refus(400, "resume : une liste d'objets"), Ok)? };
        qui.exiger(if reprise.is_empty() { "demander" } else { "approuver" })?;
        let fil = self.fil(entree["threadId"].as_str().unwrap_or(""), true)?;
        let mut porte = prendre(&fil.porte);                     // Un seul des deux clics passera cette porte.
        let (mut question, mut decisions) = (None, Vec::new());
        if !reprise.is_empty() {
            let texte = canon(&entree["resume"]);
            if texte == porte.reprise {
                drop(porte);
                return Ok(fil);                                  // Le même envoi, une seconde fois : on montre l'exécution déjà lancée.
            }
            if porte.attente.is_empty() || porte.actif {
                return refus(409, "rien à décider : une décision a déjà été prise");
            }
            decisions = lire_decisions(&porte.attente, reprise)?;
            porte.reprise = texte;
        } else if porte.actif {
            return refus(409, "une exécution est en cours");
        } else if !porte.attente.is_empty() {
            return refus(409, "une décision est attendue");
        } else {
            question = Some(derniere_question(messages)?);
        }
        let Some(mut travail) = porte.repos.take() else { return refus(409, "une exécution est en cours") };
        fil.stop.store(false, Ordering::SeqCst);
        porte.actif = true;
        porte.execution = Arc::new(Execution::default());
        (travail.execution, travail.par, travail.usage) = (Arc::clone(&porte.execution), qui.nom.clone(), [0, 0]);
        travail.attente = mem::take(&mut porte.attente);
        drop(porte);
        let (moi, le_fil, run) = (Arc::clone(self), Arc::clone(&fil), run.to_string());
        thread::spawn(move || moi.derouler(&le_fil, travail, &run, question, decisions));
        Ok(fil)
    }

    fn derouler(&self, fil: &Fil, mut t: Travail, run: &str, question: Option<String>, decisions: Vec<Decision>) {
        t.messages.extend(question.map(|content| Message { id: identifiant(), role: "user".into(), content, ..Message::default() }));
        t.emettre("RUN_STARTED", json!({"threadId": fil.ident, "runId": run, "protocolVersion": VERSION}));
        t.emettre("MESSAGES_SNAPSHOT", json!({"messages": t.messages}));
        t.emettre("STATE_SNAPSHOT", json!({"snapshot": t.etat}));
        let resultat = self.boucler(fil, &mut t, decisions);
        let finir = |t: &Travail, issue: Value| {
            let [entree, sortie] = t.usage;
            t.emettre("RUN_FINISHED", json!({"threadId": fil.ident, "runId": run, "outcome": issue, "usage": [{"inputTokens": entree, "outputTokens": sortie, "totalTokens": entree + sortie}]}));
        };
        match resultat {
            Ok(attente) => {
                finir(&t, if attente.is_empty() { json!({"type": "success"}) } else { json!({"type": "interrupt", "interrupts": attente.iter().map(interruption).collect::<Vec<_>>()}) });
                t.attente = attente;
            }
            Err(arret) => {                                      // Rien ne doit laisser la page attendre pour toujours.
                while t.fermer() {}
                t.solder();
                if fil.verifier_arret().is_err() {
                    finir(&t, json!({"type": "cancelled"}));
                } else {
                    let (journal, message) = match arret {
                        Arret::Refus(_, raison) => (raison.clone(), raison),
                        Arret::Panne(detail) => (detail, "le modèle ou un outil ne répond pas".into()),
                        Arret::Annule => ("annulé".into(), "annulé".into()),
                    };
                    eprintln!("exécution en échec : {journal}");
                    t.emettre("RUN_ERROR", json!({"message": message, "code": "execution"}));
                }
            }
        }
        fil.ranger(t);
    }

    fn boucler(&self, fil: &Fil, t: &mut Travail, decisions: Vec<Decision>) -> Result<Vec<Demande>, Arret> {
        if !decisions.is_empty() {
            let encore = self.appliquer_tout(fil, t, decisions)?;
            if !encore.is_empty() {
                return Ok(encore);
            }
        }
        for _ in 0..TOURS_MAX {
            t.etat.tour += 1;
            t.delta("replace", "/tour", t.etat.tour);
            t.ouvrir("STEP_STARTED", "STEP_FINISHED", json!({"stepName": "réflexion"}));
            let appels = self.interroger(fil, t)?;
            t.fermer();
            if appels.is_empty() {
                return Ok(Vec::new());
            }
            t.ouvrir("STEP_STARTED", "STEP_FINISHED", json!({"stepName": "outils"}));
            let mut attente = Vec::new();
            for appel in &appels {
                attente.extend(self.traiter(fil, t, appel)?);
            }
            t.fermer();
            if !attente.is_empty() {
                return Ok(attente);
            }
        }
        refus(500, format!("arrêt après {TOURS_MAX} tours"))
    }

    fn appliquer_tout(&self, fil: &Fil, t: &mut Travail, decisions: Vec<Decision>) -> Result<Vec<Demande>, Arret> {
        let attente = mem::take(&mut t.attente);
        for (a, d) in attente.iter().zip(&decisions) {           // D'abord écrire toutes les décisions. Ensuite agir.
            let (accord, arguments, motif) = match d { Decision::Oui { arguments, motif, .. } => (true, arguments, motif), Decision::Non { arguments, motif } => (false, arguments, motif) };
            self.registre.noter(json!({"genre": "décision", "fil": fil.ident, "appel": a.appel, "outil": a.outil, "propose": a.arguments, "arguments": arguments, "accord": accord, "motif": motif, "par": t.par,
                                       "vu": a.apercu["resume"]}))?;
        }
        t.ouvrir("STEP_STARTED", "STEP_FINISHED", json!({"stepName": "décisions"}));
        let (mut encore, mut refusee) = (Vec::new(), false);
        for (a, d) in attente.into_iter().zip(decisions) {       // Dans l'ordre voulu par l'agent : la suite dépend peut-être du début.
            fil.verifier_arret()?;
            match d {
                Decision::Oui { .. } if refusee => encore.push(self.redemander(a, "Une action prévue juste avant a été refusée. ")),
                Decision::Oui { arguments, empreinte, .. } => encore.extend(self.appliquer(fil, t, a, arguments, &empreinte)?),
                Decision::Non { motif, .. } => {
                    refusee = true;
                    t.agi(&a.outil, "refusée");
                    t.rendre(&a.appel, &json!({"refuse_par": t.par, "motif": motif, "conseil": "Rien n'a été fait. Ne reproposez pas cette action."}));
                }
            }
        }
        t.fermer();
        Ok(encore)
    }

    /// Lit, agit selon la règle, ou rend une demande d'accord.
    fn traiter(&self, fil: &Fil, t: &mut Travail, appel: &Appel) -> Result<Option<Demande>, Arret> {
        fil.verifier_arret()?;
        let nom = appel.function.name.as_str();
        let mut echouer = |raison: &str| {
            t.rendre(&appel.id, &json!({"erreur": raison}));
            Ok(None)
        };
        let Some(arguments) = serde_json::from_str::<Value>(&appel.function.arguments).ok().filter(Value::is_object) else { return echouer("arguments illisibles") };
        let Some(effet) = self.monde.effet.get(nom) else { return echouer("outil inconnu") };
        if !effet {
            let valeurs = arguments.as_object().into_iter().flat_map(|o| o.values()).map(|v| v.as_str().map_or_else(|| v.to_string(), String::from));
            let lecture = [nom.to_string()].into_iter().chain(valeurs).collect::<Vec<_>>().join(" ");
            t.etat.lectures.push(lecture.clone());
            t.delta("add", "/lectures/-", lecture);
            let (_, resultat) = self.monde.poster(&format!("/outils/{nom}"), &arguments, None)?;
            t.rendre(&appel.id, &resultat);
            return Ok(None);
        }
        let (apercu, empreinte) = match self.monde.apercu(nom, &arguments) {
            Err(Arret::Refus(_, raison)) => return echouer(&raison),
            autre => autre?,
        };
        let a = Demande { id: String::new(), appel: appel.id.clone(), outil: nom.into(), arguments, apercu, empreinte, expire: 0, prevenir: String::new() };
        if a.apercu["reversible"] == true && a.apercu["touches"].as_i64().is_some_and(|n| n <= self.seuil) {
            self.registre.noter(json!({"genre": "décision", "fil": fil.ident, "appel": a.appel, "outil": nom, "propose": a.arguments, "arguments": a.arguments, "accord": true,
                                       "motif": "réversible, personne n'est touché", "par": "règle", "vu": a.apercu["resume"]}))?;
            let (arguments, apercu) = (a.arguments.clone(), a.apercu.clone());
            return self.agir(fil, t, a, arguments, &apercu);
        }
        Ok(Some(self.redemander(a, "")))
    }

    fn redemander(&self, a: Demande, prevenir: &str) -> Demande {
        Demande { id: identifiant(), expire: maintenant() + self.delai.as_millis() as i64, prevenir: prevenir.into(), ..a }
    }

    fn appliquer(&self, fil: &Fil, t: &mut Travail, a: Demande, arguments: Value, vue: &str) -> Result<Option<Demande>, Arret> {
        let (apercu, empreinte) = match self.monde.apercu(&a.outil, &arguments) {
            Err(Arret::Refus(_, raison)) => return Ok(Some(self.redemander(a, &format!("Modification impossible : {raison}. ")))),
            autre => autre?,
        };
        if empreinte != vue {                                    // La personne a dit oui à autre chose que ce qui se passerait.
            return Ok(Some(self.redemander(Demande { arguments, apercu, empreinte, ..a }, "La situation a changé. ")));
        }
        self.agir(fil, t, a, arguments, &apercu)
    }

    fn agir(&self, fil: &Fil, t: &mut Travail, a: Demande, arguments: Value, apercu: &Value) -> Result<Option<Demande>, Arret> {
        let action = json!({"outil": a.outil, "arguments": arguments, "version": apercu["version"]});
        let envoyer = || self.monde.poster("/actions", &action, Some(&a.appel));
        let Ok((code, mut resultat)) = envoyer().or_else(|_| envoyer()) else {    // Réponse perdue : la même clé rend la même réponse, sans agir deux fois.
            self.registre.noter(json!({"genre": "inconnu", "fil": fil.ident, "appel": a.appel, "outil": a.outil}))?;
            return refus(502, format!("{} : résultat inconnu, vérifiez avant de recommencer", a.outil));
        };
        if code == 409 {
            let (apercu, empreinte) = self.monde.apercu(&a.outil, &arguments)?;
            return Ok(Some(self.redemander(Demande { arguments, apercu, empreinte, ..a }, "La situation a changé. ")));
        }
        self.registre.noter(json!({"genre": "résultat", "fil": fil.ident, "appel": a.appel, "outil": a.outil, "resultat": resultat}))?;
        t.agi(&a.outil, if code == 200 { "faite" } else { "en échec" });
        if arguments != a.arguments {
            resultat["modifie_par_la_personne"] = arguments;
        }
        t.rendre(&a.appel, &resultat);
        Ok(None)
    }

    // ---------------- Parler au modèle ----------------

    fn corps(&self, messages: &[Message]) -> Value {
        let consigne = json!({"role": "system", "content": CONSIGNE});
        let suite = messages.iter().map(|m| match (&m.appel, m.appels.is_empty()) {
            (Some(appel), _) => json!({"role": "tool", "tool_call_id": appel, "content": m.content}),
            (None, true) => json!({"role": m.role, "content": m.content}),
            (None, false) => json!({"role": m.role, "content": m.content, "tool_calls": m.appels}),
        });
        let messages: Vec<Value> = [consigne].into_iter().chain(suite).collect();
        json!({"model": self.nom, "temperature": 0, "stream": true, "stream_options": {"include_usage": true}, "tools": self.monde.outils, "messages": messages})
    }

    /// Relaie la réponse morceau par morceau. Rend les appels d'outils complets.
    fn interroger(&self, fil: &Fil, t: &mut Travail) -> Result<Vec<Appel>, Arret> {
        let silence = Some(Duration::from_secs(120));            // Seul le silence est limité, pas la durée du flux.
        let client = ureq::Agent::from(ureq::Agent::config_builder().http_status_as_error(false).max_redirects(0).timeout_connect(silence).timeout_recv_response(silence).timeout_per_read(silence).build());
        prendre(&fil.porte).couper = Some(client.clone());
        let ident = identifiant();
        let mut texte = String::new();
        let resultat = fil.verifier_arret().and_then(|()| self.recevoir(fil, t, &client, &ident, &mut texte));
        prendre(&fil.porte).couper = None;
        // Un texte coupé reste dans la conversation. Un appel coupé en deux ne sera jamais exécuté.
        let appels = resultat.as_ref().map_or_else(|_| Vec::new(), Vec::clone);
        if !texte.is_empty() || !appels.is_empty() {
            t.messages.push(Message { id: ident, role: "assistant".into(), content: texte, appel: None, appels });
        }
        resultat
    }

    fn recevoir(&self, fil: &Fil, t: &mut Travail, client: &ureq::Agent, ident: &str, texte: &mut String) -> Result<Vec<Appel>, Arret> {
        let demande = client.post(format!("{}/chat/completions", self.modele)).header("Authorization", format!("Bearer {}", self.cle));
        let reponse = demande.send_json(self.corps(&t.messages))?;
        if reponse.status() != 200 {
            return Err(Arret::Panne(format!("modèle : code {}", reponse.status())));
        }
        let mut appels: Vec<Appel> = Vec::new();
        let mut rangs: HashMap<usize, usize> = HashMap::new();   // Le numéro donné par le modèle, et la place dans notre liste.
        for ligne in BufReader::new(reponse.into_body().into_reader()).lines() {
            fil.verifier_arret()?;
            let ligne = ligne?;
            let Some(donnee) = ligne.strip_prefix("data:").map(str::trim) else { continue };
            if donnee == "[DONE]" {
                if !texte.is_empty() || !appels.is_empty() {
                    t.fermer();
                }
                return Ok(appels);
            }
            let morceau: Morceau = serde_json::from_str(donnee)?;
            if let Some(u) = morceau.usage {
                t.usage = [t.usage[0] + u.prompt_tokens, t.usage[1] + u.completion_tokens];
            }
            let Some(Choix { delta }) = morceau.choices.into_iter().next() else { continue };
            if let Some(bout) = delta.content.filter(|c| !c.is_empty()) {
                if texte.is_empty() {
                    t.ouvrir("TEXT_MESSAGE_START", "TEXT_MESSAGE_END", json!({"messageId": ident, "role": "assistant"}));
                }
                texte.push_str(&bout);
                t.emettre("TEXT_MESSAGE_CONTENT", json!({"messageId": ident, "delta": bout}));
            }
            for BoutAppel { index, function: BoutFonction { name, arguments } } in delta.tool_calls.unwrap_or_default() {
                let rang = *rangs.entry(index).or_insert_with(|| {
                    if !texte.is_empty() || !appels.is_empty() {
                        t.fermer();                              // On ferme ce qui précède avant d'ouvrir autre chose.
                    }
                    let id = identifiant();
                    t.ouvrir("TOOL_CALL_START", "TOOL_CALL_END", json!({"toolCallId": id, "toolCallName": name, "parentMessageId": ident}));
                    appels.push(Appel { id, genre: "function".into(), function: Fonction { name, arguments: String::new() } });
                    appels.len() - 1
                });
                if !arguments.is_empty() {
                    appels[rang].function.arguments.push_str(&arguments);
                    t.emettre("TOOL_CALL_ARGS", json!({"toolCallId": appels[rang].id, "delta": arguments}));
                }
            }
        }
        fil.verifier_arret()?;
        Err(Arret::Panne("réponse du modèle coupée".into()))
    }
}
