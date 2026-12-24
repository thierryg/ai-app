//! Le superviseur : il découvre les agents, répartit, attend, rassemble.
use crate::{Echec, VERSION, client, consignes, envoyer, identifiant, modele, reglage};
use serde_json::{Map, Value, json};
use std::collections::BTreeSet;
use std::io::{self, BufRead};
use std::sync::{Mutex, PoisonError};
use std::thread;
use std::time::{Duration, Instant};

struct Agent { nom: String, url: String, services: Vec<String> }

fn refus<T>(raison: impl Into<String>) -> Result<T, Echec> { Err(Echec::Refus(raison.into())) }

/// « http://machine:port » : ce qui désigne une machine dans une adresse.
fn origine(url: &str) -> Option<(String, String)> {
    let u: ureq::http::Uri = url.parse().ok()?;
    Some((u.scheme()?.to_string(), u.authority()?.to_string()))
}

/// Une carte est un texte écrit par un autre : on la contrôle.
fn decouvrir(base: &str) -> Result<Agent, Echec> {
    let (code, c) = envoyer(&client(5), &format!("{base}/.well-known/agent-card.json"), None, &[])?;
    let interface = c["supportedInterfaces"].as_array().into_iter().flatten().find(|i| code == 200 && i["protocolBinding"] == "JSONRPC" && i["protocolVersion"] == VERSION);
    let Some(url) = interface.and_then(|i| i["url"].as_str()) else { return refus("aucune interface JSON-RPC 1.0") };
    if origine(url).is_none() || origine(url) != origine(base) {
        return refus("la carte désigne une autre machine");      // Sinon, notre jeton partirait chez un inconnu.
    }
    let etiquettes = c["skills"].as_array().into_iter().flatten().flat_map(|s| s["tags"].as_array().into_iter().flatten());
    Ok(Agent { nom: c["name"].as_str().ok_or(Echec::Panne)?.into(), url: url.into(), services: etiquettes.filter_map(|t| t.as_str()?.strip_prefix("service:").map(String::from)).collect() })
}

fn appeler(url: &str, methode: &str, params: &Value) -> Result<Value, Echec> {
    let corps = json!({"jsonrpc": "2.0", "id": 1, "method": methode, "params": params});
    let (code, mut r) = envoyer(&client(10), url, Some(&corps), &[("Authorization", format!("Bearer {}", reglage("JETON", ""))), ("A2A-Version", VERSION.into())])?;
    if code != 200 || r.get("result").is_none() {
        return refus(r["error"]["message"].as_str().map_or_else(|| format!("statut {code}"), String::from));
    }
    Ok(r["result"].take())
}

struct Superviseur { demande: Value, fin: Instant, jetons: Mutex<i64>, suivi: Mutex<Vec<Value>> }

impl Superviseur {
    fn compter(&self, jetons: i64) { *self.jetons.lock().unwrap_or_else(PoisonError::into_inner) += jetons; }
    fn noter(&self, fait: Value) { self.suivi.lock().unwrap_or_else(PoisonError::into_inner).push(fait); }

    fn deleguer(&self, agent: &Agent, service: &str) -> Result<Value, Echec> {
        let message = json!({"messageId": identifiant(), "role": "ROLE_USER", "parts": [{"data": {"service": service}, "mediaType": "application/json"}],
                             "metadata": {"trajet": [reglage("NOM", "superviseur")]}});
        let params = json!({"message": message, "configuration": {"returnImmediately": true}});
        let mut tache = match appeler(&agent.url, "SendMessage", &params) {
            Err(Echec::Panne) => appeler(&agent.url, "SendMessage", &params),    // Même messageId au second essai : la tâche n'existera pas deux fois.
            premier => premier,
        }?["task"].take();
        let mut attente = Duration::from_millis(50);
        while !matches!(tache["status"]["state"].as_str().ok_or(Echec::Panne)?.trim_start_matches("TASK_STATE_"),
                        "COMPLETED" | "FAILED" | "CANCELED" | "REJECTED" | "INPUT_REQUIRED" | "AUTH_REQUIRED") {
            let id = json!({"id": tache["id"]});
            if Instant::now() >= self.fin {
                appeler(&agent.url, "CancelTask", &id)?;
                return refus("délai dépassé, tâche annulée");
            }
            thread::sleep(attente);
            attente = attente.mul_f64(1.5).min(Duration::from_secs(1));
            tache = appeler(&agent.url, "GetTask", &id)?;
        }
        let statut = &tache["status"];
        if statut["state"] != "TASK_STATE_COMPLETED" {
            return refus(statut["message"]["parts"][0]["text"].as_str().or(statut["state"].as_str()).unwrap_or("échec"));
        }
        self.compter(tache["artifacts"][0]["metadata"]["jetons"].as_i64().unwrap_or(0));
        Ok(tache["artifacts"][0]["parts"][0]["data"].take())
    }

    /// Essaie chaque agent capable, l'un après l'autre. Rend le rapport, ou la dernière raison d'échec.
    fn confier(&self, service: &str, agents: &[Agent]) -> Result<Value, String> {
        let mut resultat = Err("aucun agent ne connaît ce service".to_string());
        for agent in agents.iter().filter(|a| a.services.iter().any(|s| s == service)) {
            let debut = Instant::now();
            resultat = self.deleguer(agent, service).and_then(|r| if r["service"] == service { Ok(r) } else { refus("rapport d'un autre service") }).map_err(|e| e.texte("agent injoignable"));
            let texte = resultat.as_ref().err().map_or("rapport reçu", String::as_str);
            self.noter(json!({"service": service, "agent": agent.nom, "resultat": texte, "ms": debut.elapsed().as_millis() as u64}));
            if resultat.is_ok() || Instant::now() >= self.fin {
                break;
            }
        }
        resultat
    }

    fn planifier(&self, connus: &BTreeSet<String>) -> Vec<String> {
        let tous: Vec<String> = connus.iter().cloned().collect();
        if tous.is_empty() {
            return tous;
        }
        let schema = json!({"type": "object", "additionalProperties": false, "required": ["services"], "properties": {"services": {"type": "array", "items": {"type": "string", "enum": tous}}}});
        let texte = format!("Services : {}\nDemande : {}", tous.join(", "), self.demande["demande"].as_str().unwrap_or(""));
        let Ok((plan, jetons)) = modele(&client(300), consignes()["plan"].as_str().unwrap_or(""), &texte, Some(&schema)) else { return tous };
        self.compter(jetons);
        let choisis: Vec<String> = tous.iter().filter(|s| plan["services"].as_array().is_some_and(|p| p.iter().any(|x| x == s.as_str()))).cloned().collect();
        if choisis.is_empty() { tous } else { choisis }          // Un plan vide ou perdu : on examine tout.
    }

    fn rediger(&self, rapports: &Map<String, Value>, manquants: &Map<String, Value>, premiere: Option<&str>) -> String {
        let absents: Vec<&str> = manquants.keys().map(String::as_str).collect();
        let sans = if absents.is_empty() { String::new() } else { format!("Sans rapport : {}.", absents.join(", ")) };
        if rapports.is_empty() {                                 // Rien à résumer : un modèle inventerait.
            return sans;
        }
        let faits: Vec<String> = rapports.iter().map(|(s, r)| format!("{s} : {}{}", r["cause"].as_str().unwrap_or("?"), r["heure"].as_str().map_or(String::new(), |h| format!(" depuis {h}")))).collect();
        let question = format!("Demande : {}\nRapports :\n{}\nPremière panne : {}\n{sans}", self.demande["demande"].as_str().unwrap_or("bilan de la nuit"), faits.join("\n"), premiere.unwrap_or("aucune"));
        let texte = match modele(&client(300), consignes()["synthese"].as_str().unwrap_or(""), &question, None) {
            Ok((texte, jetons)) => {
                self.compter(jetons);
                texte.as_str().unwrap_or("").to_string()
            }
            Err(_) => faits.join(" ; "),                         // Sans modèle, les faits suffisent.
        };
        format!("{} {sans}", texte.trim()).trim().into()         // Le manque est écrit par le programme : le modèle pourrait l'oublier.
    }

    fn conduire(&self) -> Value {
        let bases: Vec<String> = serde_json::from_str(&reglage("AGENTS", "[]")).expect("AGENTS : une liste JSON");
        // thread::scope attend tous les fils avant de rendre la main : ils peuvent emprunter « self » sans danger.
        let agents: Vec<Agent> = thread::scope(|g| {
            let fils: Vec<_> = bases.iter().map(|base| g.spawn(move || decouvrir(base).map_err(|e| self.noter(json!({"agent": base, "resultat": e.texte("agent injoignable")}))))).collect();
            fils.into_iter().filter_map(|f| f.join().ok()?.ok()).collect()
        });
        let voulus: Vec<String> = self.demande["services"].as_array().into_iter().flatten().filter_map(|s| s.as_str().map(String::from)).collect();
        let services = if voulus.is_empty() { self.planifier(&agents.iter().flat_map(|a| a.services.iter().cloned()).collect()) } else { voulus };
        let resultats: Vec<Result<Value, String>> = thread::scope(|g| {
            let fils: Vec<_> = services.iter().map(|s| g.spawn(|| self.confier(s, &agents))).collect();
            fils.into_iter().map(|f| f.join().unwrap_or_else(|_| Err("panne interne".into()))).collect()
        });
        let (mut rapports, mut manquants) = (Map::new(), Map::new());
        for (service, resultat) in services.iter().zip(resultats) {
            match resultat {
                Ok(rapport) => rapports.insert(service.clone(), rapport),
                Err(raison) => manquants.insert(service.clone(), raison.into()),
            };
        }
        // Comparer des heures n'est pas un travail de modèle.
        let pannes = rapports.values().filter(|r| r["cause"] != "aucune" && r["cause"] != "dependance");
        let premiere = pannes.min_by_key(|r| r["heure"].as_str().unwrap_or("~").to_string()).and_then(|r| r["service"].as_str());
        let etat = if rapports.is_empty() { "echec" } else if manquants.is_empty() { "complet" } else { "partiel" };
        let reponse = self.rediger(&rapports, &manquants, premiere);
        json!({"etat": etat, "premiere": premiere, "rapports": rapports, "manquants": manquants, "reponse": reponse,
               "jetons": *self.jetons.lock().unwrap_or_else(PoisonError::into_inner), "suivi": *self.suivi.lock().unwrap_or_else(PoisonError::into_inner)})
    }
}

pub fn servir() {
    for ligne in io::stdin().lock().lines().map_while(Result::ok) {
        let Ok(demande) = serde_json::from_str::<Value>(&ligne) else {
            eprintln!("demande illisible");
            continue;
        };
        let delai = Duration::from_secs_f64(demande["delai"].as_f64().unwrap_or(60.0).clamp(0.0, 86_400.0));
        println!("{}", Superviseur { demande, fin: Instant::now() + delai, jetons: Mutex::default(), suivi: Mutex::default() }.conduire());
    }
}
