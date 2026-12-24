//! Le spécialiste : un serveur A2A qui lit des journaux.
use crate::http::{self, Requete};
use crate::{Echec, OCTETS_MAX, VERSION, client, consignes, identifiant, modele, reglage};
use serde_json::{Value, json};
use std::collections::{BTreeMap, HashMap};
use std::net::TcpListener;
use std::path::PathBuf;
use std::sync::{Arc, Condvar, Mutex, MutexGuard, PoisonError};
use std::time::SystemTime;
use std::{fs, io, thread};

const RELAIS_MAX: usize = 3;
const GARDEES: usize = 500;

#[derive(Clone, Copy, PartialEq)]
enum Etat { Soumise, EnCours, Question, Finie, Ratee, Annulee, Refusee }

impl Etat {
    /// Sans cas par défaut : ajoutez un état, et le compilateur vous mène ici.
    fn nom(self) -> &'static str {
        match self {
            Etat::Soumise => "TASK_STATE_SUBMITTED", Etat::EnCours => "TASK_STATE_WORKING", Etat::Question => "TASK_STATE_INPUT_REQUIRED",
            Etat::Finie => "TASK_STATE_COMPLETED", Etat::Ratee => "TASK_STATE_FAILED", Etat::Annulee => "TASK_STATE_CANCELED", Etat::Refusee => "TASK_STATE_REJECTED",
        }
    }
    fn terminal(self) -> bool { matches!(self, Etat::Finie | Etat::Ratee | Etat::Annulee | Etat::Refusee) }
}

struct Tache { id: String, qui: String, contexte: String, etat: Etat, texte: Option<String>, numero: u128, date: String, artefact: Option<Value>, appel: Option<ureq::Agent> }

/// L'heure UTC, en ISO 8601. La bibliothèque standard ne connaît pas le calendrier ; ce calcul est celui de Howard Hinnant.
fn date(nanos: u128) -> String {
    let (s, ms) = ((nanos / 1_000_000_000) as i64, nanos / 1_000_000 % 1000);
    let z = s.div_euclid(86_400) + 719_468;
    let ere = z.div_euclid(146_097);
    let jour_ere = z.rem_euclid(146_097);
    let an_ere = (jour_ere - jour_ere / 1460 + jour_ere / 36_524 - jour_ere / 146_096) / 365;
    let jour_an = jour_ere - (365 * an_ere + an_ere / 4 - an_ere / 100);
    let m = (5 * jour_an + 2) / 153;
    let (jour, mois) = (jour_an - (153 * m + 2) / 5 + 1, if m < 10 { m + 3 } else { m - 9 });
    let an = an_ere + ere * 400 + i64::from(mois <= 2);
    format!("{an:04}-{mois:02}-{jour:02}T{:02}:{:02}:{:02}.{ms:03}Z", s / 3600 % 24, s / 60 % 60, s % 60)
}

impl Tache {
    fn passer(&mut self, etat: Etat, texte: Option<String>) {
        self.numero = SystemTime::UNIX_EPOCH.elapsed().map_or(0, |d| d.as_nanos());
        (self.etat, self.texte, self.date) = (etat, texte, date(self.numero));
    }

    fn vue(&self, artefacts: bool) -> Value {
        let mut v = json!({"id": self.id, "contextId": self.contexte, "status": {"state": self.etat.nom(), "timestamp": self.date}});
        if let Some(texte) = &self.texte {
            v["status"]["message"] = json!({"messageId": identifiant(), "role": "ROLE_AGENT", "taskId": self.id, "contextId": self.contexte, "parts": [{"text": texte}]});
        }
        if let Some(artefact) = self.artefact.as_ref().filter(|_| artefacts) {
            v["artifacts"] = json!([artefact]);
        }
        v
    }
}

/// Une erreur JSON-RPC, prête à partir.
struct Erreur(Value);

fn erreur(code: i32, message: &str) -> Erreur {
    Erreur(json!({"code": code, "message": message}))
}
fn raison(code: i32, message: &str, raison: &str) -> Erreur {
    Erreur(json!({"code": code, "message": message, "data": [{"@type": "type.googleapis.com/google.rpc.ErrorInfo", "reason": raison, "domain": "a2a-protocol.org"}]}))
}
fn champ(champ: &str, message: &str) -> Erreur {
    Erreur(json!({"code": -32602, "message": message, "data": [{"@type": "type.googleapis.com/google.rpc.BadRequest", "fieldViolations": [{"field": champ, "description": message}]}]}))
}

#[derive(Default)]
struct Donnees { taches: Vec<Tache>, messages: HashMap<(String, String), String>, libres: usize }

impl Donnees {
    fn tache(&mut self, id: &str) -> Option<&mut Tache> { self.taches.iter_mut().find(|t| t.id == id) }

    /// « Pas à vous » et « n'existe pas » : la même réponse.
    fn mienne(&mut self, id: &Value, qui: &str) -> Result<&mut Tache, Erreur> {
        id.as_str().and_then(|id| self.tache(id)).filter(|t| t.qui == qui).ok_or_else(|| raison(-32001, "tâche inconnue", "TASK_NOT_FOUND"))
    }

    fn oublier(&mut self) {
        while self.taches.len() > GARDEES && let Some(i) = self.taches.iter().position(|t| t.etat.terminal()) {
            let vieille = self.taches.remove(i);
            self.messages.retain(|_, id| *id != vieille.id);
        }
    }
}

struct Specialiste { nom: String, url: String, jetons: HashMap<String, String>, donnees: Mutex<Donnees>, change: Condvar }

fn journaux() -> BTreeMap<String, PathBuf> {
    let fichiers = fs::read_dir(reglage("JOURNAUX", ".")).into_iter().flatten().flatten().filter(|f| f.file_type().is_ok_and(|t| t.is_file()));
    fichiers.map(|f| f.path()).filter(|c| c.extension().is_some_and(|e| e == "log")).filter_map(|c| Some((c.file_stem()?.to_str()?.to_string(), c.clone()))).collect()
}

fn enqueter(client: &ureq::Agent, service: &str) -> Result<(Value, i64), Echec> {
    let journal = fs::read_to_string(journaux().get(service).ok_or(Echec::Panne)?)?;
    let lignes: Vec<&str> = journal.lines().collect();
    let numerotees: Vec<String> = lignes.iter().enumerate().map(|(n, l)| format!("{}| {l}", n + 1)).collect();
    let (mut total, mut remarque) = (0, String::new());
    for _ in 0..2 {
        let question = format!("### {service}\n{}\n\nQuelle est la cause ?{remarque}", numerotees.join("\n"));
        let (r, jetons) = modele(client, consignes()["lecteur"].as_str().unwrap_or(""), &question, Some(&consignes()["schema_rapport"]))?;
        total += jetons;
        let cause = r["cause"].as_str().ok_or(Echec::Panne)?;
        if cause == "aucune" {
            return Ok((json!({"service": service, "cause": "aucune", "heure": null, "preuve": null}), total));
        }
        // Le modèle montre une ligne, le programme la recopie : rien ne s'invente.
        if let Some(preuve) = r["ligne"].as_u64().and_then(|n| lignes.get((n as usize).checked_sub(1)?)) {
            return Ok((json!({"service": service, "cause": cause, "heure": preuve.split(' ').next(), "preuve": preuve}), total));
        }
        remarque = format!(" Le numéro de ligne va de 1 à {}.", lignes.len());
    }
    Err(Echec::Refus("aucune preuve : la ligne citée n'existe pas".into()))
}

impl Specialiste {
    fn verrou(&self) -> MutexGuard<'_, Donnees> { self.donnees.lock().unwrap_or_else(PoisonError::into_inner) }
    fn attendre<'a>(&self, garde: MutexGuard<'a, Donnees>) -> MutexGuard<'a, Donnees> { self.change.wait(garde).unwrap_or_else(PoisonError::into_inner) }

    // ---- Le travail ----

    fn travailler(&self, id: &str, service: &str) {
        let client = client(300);
        let mut donnees = self.verrou();
        loop {                                                   // Attendre une place libre, sauf si l'on nous annule entre-temps.
            let libre = donnees.libres > 0;
            let Some(tache) = donnees.tache(id).filter(|t| t.etat == Etat::Soumise) else { return };
            if libre {
                tache.passer(Etat::EnCours, None);
                tache.appel = Some(client.clone());
                break;
            }
            donnees = self.attendre(donnees);
        }
        donnees.libres -= 1;
        drop(donnees);                                           // Le verrou n'est jamais gardé pendant l'appel au modèle.
        let resultat = enqueter(&client, service);
        let mut donnees = self.verrou();
        donnees.libres += 1;
        if let Some(tache) = donnees.tache(id).filter(|t| t.etat == Etat::EnCours) {    // Annulée pendant le travail : on jette le résultat.
            tache.appel = None;
            match resultat {
                Ok((rapport, jetons)) => {
                    tache.artefact = Some(json!({"artifactId": "rapport", "name": "rapport", "parts": [{"data": rapport, "mediaType": "application/json"}], "metadata": {"jetons": jetons}}));
                    tache.passer(Etat::Finie, None);
                }
                Err(e) => tache.passer(Etat::Ratee, Some(e.texte("le modèle ne répond pas"))),
            }
        }
        self.change.notify_all();
    }

    // ---- Le protocole ----

    fn envoyer(self: &Arc<Self>, params: &Value, qui: &str) -> Result<Value, Erreur> {
        let m = &params["message"];
        let numero = m["messageId"].as_str().filter(|n| !n.is_empty()).ok_or_else(|| champ("message.messageId", "message.messageId est obligatoire"))?;
        if m["role"] != "ROLE_USER" {
            return Err(champ("message.role", "message.role doit valoir ROLE_USER"));
        }
        let parts = m["parts"].as_array().filter(|p| !p.is_empty() && p.iter().all(|x| x.as_object().is_some_and(|o| !o.is_empty())))
            .ok_or_else(|| champ("message.parts", "message.parts doit contenir au moins une partie"))?;
        if parts.iter().any(|p| p.get("raw").is_some() || p.get("url").is_some()) {
            return Err(raison(-32005, "cet agent lit du texte et du JSON, pas des fichiers", "CONTENT_TYPE_NOT_SUPPORTED"));
        }
        let mut donnees = self.verrou();
        let cle = (qui.to_string(), numero.to_string());         // Le même message, renvoyé après une coupure : la même tâche.
        let id = match donnees.messages.get(&cle) {
            Some(id) => id.clone(),
            None => {
                let id = self.accueillir(&mut donnees, m, parts, qui)?;
                donnees.messages.insert(cle, id.clone());
                donnees.oublier();
                id
            }
        };
        loop {
            let tache = donnees.tache(&id).ok_or_else(|| raison(-32001, "tâche inconnue", "TASK_NOT_FOUND"))?;
            if params["configuration"]["returnImmediately"] == true || tache.etat.terminal() || tache.etat == Etat::Question {
                return Ok(json!({"task": tache.vue(true)}));
            }
            donnees = self.attendre(donnees);
        }
    }

    /// Rend l'identifiant de la tâche, nouvelle ou poursuivie.
    fn accueillir(self: &Arc<Self>, donnees: &mut Donnees, m: &Value, parts: &[Value], qui: &str) -> Result<String, Erreur> {
        let contexte = m["contextId"].as_str().filter(|c| !c.is_empty());
        let id = if m["taskId"].as_str().is_some_and(|t| !t.is_empty()) {
            let tache = donnees.mienne(&m["taskId"], qui)?;
            if contexte.is_some_and(|c| c != tache.contexte) {
                return Err(champ("message.contextId", "contextId ne correspond pas à cette tâche"));
            }
            if tache.etat != Etat::Question {
                return Err(raison(-32004, "cette tâche n'attend pas de message", "UNSUPPORTED_OPERATION"));
            }
            tache.id.clone()
        } else {
            let id = identifiant();
            donnees.taches.push(Tache { id: id.clone(), qui: qui.into(), contexte: contexte.map_or_else(identifiant, String::from), etat: Etat::Soumise, texte: None,
                                        numero: 0, date: String::new(), artefact: None, appel: None });
            id
        };
        let trajet: Vec<String> = m["metadata"]["trajet"].as_array().into_iter().flatten().map(|x| x.as_str().map_or_else(|| x.to_string(), String::from)).collect();
        let connus = journaux();
        let liste = connus.keys().cloned().collect::<Vec<_>>().join(", ");
        let service = parts.iter().find_map(|p| p["data"].get("service")).map(|s| s.as_str().unwrap_or("").to_string()).or_else(|| {
            let texte: Vec<_> = parts.iter().filter_map(|p| p["text"].as_str()).collect();
            let texte = texte.join(" ").to_lowercase().replace(['.', '?', ','], " ");
            let mut nommes = connus.keys().filter(|s| texte.split_whitespace().any(|mot| mot == s.as_str()));
            nommes.next().filter(|_| nommes.next().is_none()).cloned()
        });
        let (etat, texte) = if trajet.contains(&self.nom) || trajet.len() > RELAIS_MAX {    // Je l'ai déjà eue en main : la reprendre serait tourner en rond.
            (Etat::Refusee, Some(format!("boucle de délégation : {}", trajet.join(" → "))))
        } else {
            match &service {
                None => (Etat::Question, Some(format!("Quel service ? Je connais : {liste}"))),
                Some(s) if !connus.contains_key(s) => (Etat::Refusee, Some(format!("service inconnu. Je connais : {liste}"))),
                Some(_) => (Etat::Soumise, None),
            }
        };
        if let Some(tache) = donnees.tache(&id) {
            tache.passer(etat, texte);
        }
        if let (Etat::Soumise, Some(service)) = (etat, service) {
            let (moi, id) = (Arc::clone(self), id.clone());
            thread::spawn(move || moi.travailler(&id, &service));
        }
        self.change.notify_all();
        Ok(id)
    }

    fn annuler(&self, params: &Value, qui: &str) -> Result<Value, Erreur> {
        let mut donnees = self.verrou();
        let tache = donnees.mienne(&params["id"], qui)?;
        if tache.etat.terminal() {
            return Err(raison(-32002, "cette tâche est terminée", "TASK_NOT_CANCELABLE"));
        }
        tache.passer(Etat::Annulee, None);
        if let Some(appel) = tache.appel.take() {
            appel.shutdown();                                    // Couper l'appel au modèle : sinon il calcule, et se paie, pour rien.
        }
        self.change.notify_all();
        Ok(tache.vue(true))
    }

    fn lister(&self, params: &Value, qui: &str) -> Result<Value, Erreur> {
        let taille = params.get("pageSize").map_or(Some(50), Value::as_u64).filter(|n| (1..=100).contains(n)).ok_or_else(|| champ("pageSize", "pageSize va de 1 à 100"))? as usize;
        let voulu = |nom: &str| params[nom].as_str().filter(|v| !v.is_empty() && *v != "TASK_STATE_UNSPECIFIED");
        let suite = voulu("pageToken").map(str::parse::<u128>).transpose().map_err(|_| champ("pageToken", "pageToken inconnu"))?;
        let donnees = self.verrou();
        let mut choix: Vec<&Tache> = donnees.taches.iter().filter(|t| t.qui == qui && voulu("contextId").is_none_or(|c| c == t.contexte) && voulu("status").is_none_or(|e| e == t.etat.nom())).collect();
        choix.sort_by_key(|t| std::cmp::Reverse(t.numero));
        let total = choix.len();
        choix.retain(|t| suite.is_none_or(|n| t.numero < n));
        let page = &choix[..taille.min(choix.len())];
        let suivante = if choix.len() > taille { page[taille - 1].numero.to_string() } else { String::new() };
        let vues: Vec<Value> = page.iter().map(|t| t.vue(params["includeArtifacts"] == true)).collect();
        Ok(json!({"tasks": vues, "totalSize": total, "pageSize": page.len(), "nextPageToken": suivante}))
    }

    fn repondre(self: &Arc<Self>, demande: &Value, version: &str, qui: &str) -> Result<Value, Erreur> {
        let vide = json!({});
        let params = demande.get("params").unwrap_or(&vide);
        if !params.is_object() {
            return Err(erreur(-32602, "params doit être un objet"));
        }
        if version != VERSION {                                  // Sans en-tête, la norme impose de lire « 0.3 ».
            let lue = if version.is_empty() { "0.3" } else { version };
            return Err(raison(-32009, &format!("version {lue} non prise en charge ; cet agent parle : {VERSION}"), "VERSION_NOT_SUPPORTED"));
        }
        match demande["method"].as_str().unwrap_or("") {
            "SendMessage" => self.envoyer(params, qui),
            "GetTask" => self.verrou().mienne(&params["id"], qui).map(|t| t.vue(true)),
            "CancelTask" => self.annuler(params, qui),
            "ListTasks" => self.lister(params, qui),
            "SendStreamingMessage" | "SubscribeToTask" | "GetExtendedAgentCard" => Err(raison(-32004, "la carte de cet agent n'annonce pas cette capacité", "UNSUPPORTED_OPERATION")),
            m if m.ends_with("TaskPushNotificationConfig") || m.ends_with("TaskPushNotificationConfigs") => Err(raison(-32003, "cet agent n'envoie pas de notification", "PUSH_NOTIFICATION_NOT_SUPPORTED")),
            _ => Err(erreur(-32601, "méthode inconnue")),
        }
    }

    fn traiter(self: &Arc<Self>, corps: &[u8], version: &str, qui: &str) -> Value {
        let Ok(demande) = serde_json::from_slice::<Value>(corps) else {
            return json!({"jsonrpc": "2.0", "id": null, "error": {"code": -32700, "message": "JSON illisible"}});
        };
        let id = &demande["id"];
        if demande["jsonrpc"] != "2.0" || !demande["method"].is_string() || !(id.is_string() || id.is_i64() || id.is_u64()) {
            return json!({"jsonrpc": "2.0", "id": null, "error": {"code": -32600, "message": "demande JSON-RPC attendue"}});
        }
        match self.repondre(&demande, version, qui) {
            Ok(resultat) => json!({"jsonrpc": "2.0", "id": id, "result": resultat}),
            Err(Erreur(e)) => json!({"jsonrpc": "2.0", "id": id, "error": e}),
        }
    }

    fn carte(&self) -> Value {
        let services: Vec<String> = journaux().into_keys().collect();
        let etiquettes: Vec<String> = services.iter().map(|s| format!("service:{s}")).collect();
        let exemples: Vec<String> = services.first().map(|s| format!("{{\"service\": \"{s}\"}}")).into_iter().collect();
        json!({"name": self.nom, "description": format!("Lit les journaux de : {}. Rend la cause d'une panne, avec sa preuve. Ne répare rien.", services.join(", ")), "version": "1.0.0",
               "supportedInterfaces": [{"url": self.url, "protocolBinding": "JSONRPC", "protocolVersion": VERSION}],
               "capabilities": {"streaming": false, "pushNotifications": false}, "defaultInputModes": ["application/json", "text/plain"], "defaultOutputModes": ["application/json"],
               "securitySchemes": {"jeton": {"httpAuthSecurityScheme": {"scheme": "Bearer"}}}, "securityRequirements": [{"schemes": {"jeton": {"list": []}}}],
               "skills": [{"id": "enqueter", "name": "Enquêter sur un service", "description": "Cherche la cause d'une panne dans un journal.", "tags": etiquettes, "examples": exemples}]})
    }
}

fn traiter(agent: &Arc<Specialiste>, r: Requete) -> io::Result<()> {
    let rendre = |code, objet: Value, entetes: &[(&str, String)]| r.repondre(code, objet.to_string().as_bytes(), "application/json", entetes);
    match (r.methode.as_str(), r.chemin.as_str()) {
        ("GET", "/.well-known/agent-card.json") => {             // Publique : elle dit comment s'identifier, pas les secrets.
            let carte = agent.carte();
            let resume = ring::digest::digest(&ring::digest::SHA256, carte.to_string().as_bytes());
            let marque = format!("\"{}\"", resume.as_ref()[..8].iter().map(|o| format!("{o:02x}")).collect::<String>());
            if r.entete("if-none-match") == marque {             // Le client a déjà cette version.
                return r.repondre(304, b"", "application/json", &[]);
            }
            rendre(200, carte, &[("Cache-Control", "max-age=60".into()), ("ETag", marque)])
        }
        ("POST", "/a2a") => {
            let qui = r.entete("authorization").split_once(' ').filter(|(genre, _)| genre.eq_ignore_ascii_case("bearer")).and_then(|(_, jeton)| agent.jetons.get(jeton));
            let Some(qui) = qui else { return rendre(401, json!({"erreur": "jeton attendu"}), &[("WWW-Authenticate", "Bearer".into())]) };
            let Some(corps) = &r.corps else { return rendre(413, json!({"erreur": "corps absent ou trop long"}), &[]) };
            rendre(200, agent.traiter(corps, r.entete("a2a-version"), qui), &[])
        }
        _ => rendre(404, json!({"erreur": "chemin inconnu"}), &[]),
    }
}

pub fn servir(port: u16) {
    let ecoute = TcpListener::bind((reglage("ADRESSE", "127.0.0.1"), port)).expect("ouverture du port");
    let donnees = Donnees { libres: reglage("PLACES", "2").parse().expect("PLACES : un nombre"), ..Donnees::default() };
    let agent = Specialiste { nom: reglage("NOM", "superviseur"), url: reglage("URL_PUBLIQUE", &format!("http://127.0.0.1:{port}/a2a")),
                              jetons: serde_json::from_str(&reglage("JETONS", "{}")).expect("JETONS : un objet JSON"), donnees: Mutex::new(donnees), change: Condvar::new() };
    http::servir(ecoute, OCTETS_MAX, Arc::new(agent), traiter);
}
