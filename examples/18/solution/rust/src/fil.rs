//! Une conversation, et l'exécution en cours. Une seule à la fois.
use crate::monde::{canon, identifiant, maintenant};
use crate::{Arret, prendre, refus};
use serde::{Deserialize, Serialize};
use serde_json::{Value, json};
use std::path::PathBuf;
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::{Arc, Condvar, Mutex, PoisonError};
use std::time::Duration;
use std::{fs, io, mem};

#[derive(Serialize, Deserialize, Clone)]
pub struct Fonction { pub name: String, pub arguments: String }

#[derive(Serialize, Deserialize, Clone)]
pub struct Appel { pub id: String, #[serde(rename = "type")] pub genre: String, pub function: Fonction }

#[derive(Serialize, Deserialize, Clone, Default)]
pub struct Message {
    pub id: String, pub role: String, pub content: String,
    #[serde(rename = "toolCallId", default, skip_serializing_if = "Option::is_none")]
    pub appel: Option<String>,
    #[serde(rename = "toolCalls", default, skip_serializing_if = "Vec::is_empty")]
    pub appels: Vec<Appel>,
}

#[derive(Serialize, Deserialize, Clone, Default)]
pub struct Etat { pub tour: u32, pub lectures: Vec<String>, pub actions: Vec<Value> }

/// Une action qui attend l'accord d'une personne.
#[derive(Serialize, Deserialize, Clone)]
pub struct Demande { pub id: String, pub appel: String, pub outil: String, pub arguments: Value, pub apercu: Value, pub empreinte: String, pub expire: i64, pub prevenir: String }

/// Les événements d'une exécution. On y ajoute, on n'y change rien : chaque lecteur avance à son rythme.
#[derive(Default)]
pub struct Execution { suite: Mutex<(Vec<String>, bool)>, change: Condvar }

/// Ce qui n'appartient qu'à l'exécution en cours. Rust la prête entière, en « &mut » : un second fil ne pourrait pas y toucher.
#[derive(Default)]
pub struct Travail { pub messages: Vec<Message>, pub etat: Etat, pub par: String, pub usage: [i64; 2], ouverts: Vec<(&'static str, Value)>, pub execution: Arc<Execution>, pub attente: Vec<Demande> }

#[derive(Default)]
pub struct Porte { pub actif: bool, pub attente: Vec<Demande>, pub reprise: String, pub execution: Arc<Execution>, pub couper: Option<ureq::Agent>, pub repos: Option<Travail> }

pub struct Fil { pub ident: String, fichier: PathBuf, pub stop: AtomicBool, pub porte: Mutex<Porte> }

#[derive(Serialize, Deserialize)]
struct Garde { messages: Vec<Message>, etat: Etat, attente: Vec<Demande>, reprise: String, evenements: Vec<Value> }

impl Fil {
    pub fn charger(ident: &str, fichier: PathBuf) -> Result<Self, Arret> {
        let mut porte = Porte::default();
        let mut travail = Travail::default();
        let mut lignes = Vec::new();
        if fichier.exists() {
            let g: Garde = serde_json::from_slice(&fs::read(&fichier)?)?;
            (travail.messages, travail.etat, porte.attente, porte.reprise) = (g.messages, g.etat, g.attente, g.reprise);
            lignes = g.evenements.iter().map(canon).collect();
        }
        porte.execution = Arc::new(Execution { suite: Mutex::new((lignes, true)), change: Condvar::new() });
        porte.repos = Some(travail);
        Ok(Fil { ident: ident.into(), fichier, stop: AtomicBool::new(false), porte: Mutex::new(porte) })
    }

    /// Range l'exécution finie : sur le disque d'abord, puis dans le fil, qui redevient disponible.
    pub fn ranger(&self, mut travail: Travail) {
        let mut porte = prendre(&self.porte);
        porte.attente = mem::take(&mut travail.attente);
        let evenements = prendre(&travail.execution.suite).0.iter().filter_map(|l| serde_json::from_str(l).ok()).collect();
        let g = Garde { messages: travail.messages.clone(), etat: travail.etat.clone(), attente: porte.attente.clone(), reprise: porte.reprise.clone(), evenements };
        let brouillon = self.fichier.with_extension("tmp");
        let ecrit = serde_json::to_vec(&g).map_err(io::Error::other).and_then(|o| fs::write(&brouillon, o)).and_then(|()| fs::rename(&brouillon, &self.fichier));
        if let Err(e) = ecrit {                                  // L'ancien fichier ou le nouveau, jamais une moitié.
            eprintln!("conversation non gardée : {e}");
        }
        porte.actif = false;
        let execution = Arc::clone(&travail.execution);
        porte.repos = Some(travail);
        prendre(&execution.suite).1 = true;
        execution.change.notify_all();
    }

    pub fn annuler(&self) -> Result<(), Arret> {
        let mut porte = prendre(&self.porte);
        if !porte.actif {
            return refus(409, "aucune exécution en cours");
        }
        self.stop.store(true, Ordering::SeqCst);
        if let Some(client) = porte.couper.take() {
            client.shutdown();                                   // Fermer la connexion arrête aussi le calcul du modèle.
        }
        Ok(())
    }

    pub fn verifier_arret(&self) -> Result<(), Arret> { if self.stop.load(Ordering::SeqCst) { Err(Arret::Annule) } else { Ok(()) } }

    /// Tout depuis le début de l'exécution, puis la suite. Un retardataire voit exactement la même chose que les autres.
    pub fn diffuser(&self, envoyer: impl Fn(&[u8]) -> io::Result<()>) -> io::Result<()> {
        let execution = Arc::clone(&prendre(&self.porte).execution);    // Cette exécution-là, même si une autre commence ensuite.
        let mut rang = 0;
        loop {
            let suite = prendre(&execution.suite);
            let (suite, _) = execution.change.wait_timeout_while(suite, Duration::from_secs(15), |(lignes, finie)| lignes.len() == rang && !*finie).unwrap_or_else(PoisonError::into_inner);
            let (morceau, nombre, finie) = (suite.0[rang..].iter().map(|l| format!("data: {l}\n\n")).collect::<String>(), suite.0.len(), suite.1);
            drop(suite);                                         // Jamais de verrou pendant un envoi : un lecteur lent bloquerait l'agent.
            // Un commentaire, pour que personne ne coupe une ligne muette.
            envoyer(if morceau.is_empty() && !finie { b": toujours la\n\n" } else { morceau.as_bytes() })?;
            rang = nombre;
            if finie {
                return Ok(());
            }
        }
    }
}

impl Travail {
    pub fn emettre(&self, genre: &str, mut champs: Value) {
        let mut suite = prendre(&self.execution.suite);
        champs["type"] = genre.into();
        champs["timestamp"] = maintenant().into();
        champs["metadata"] = json!({"seq": suite.0.len()});
        suite.0.push(canon(&champs));
        self.execution.change.notify_all();
    }

    /// Émet un début, et retient la fin à émettre.
    pub fn ouvrir(&mut self, debut: &str, fin: &'static str, champs: Value) {
        let reste = champs.as_object().into_iter().flatten().filter(|(nom, _)| matches!(nom.as_str(), "messageId" | "toolCallId" | "stepName")).map(|(n, v)| (n.clone(), v.clone()));
        self.ouverts.push((fin, Value::Object(reste.collect())));
        self.emettre(debut, champs);
    }

    /// Rend faux quand il ne reste rien à fermer.
    pub fn fermer(&mut self) -> bool {
        let dernier = self.ouverts.pop();
        dernier.map(|(fin, champs)| self.emettre(fin, champs)).is_some()
    }

    pub fn delta(&self, op: &str, chemin: &str, valeur: impl Into<Value>) {
        self.emettre("STATE_DELTA", json!({"delta": [{"op": op, "path": chemin, "value": valeur.into()}]}));
    }

    pub fn agi(&mut self, outil: &str, issue: &str) {
        self.etat.actions.push(json!({"outil": outil, "issue": issue}));
        self.delta("add", "/actions/-", json!({"outil": outil, "issue": issue}));
    }

    /// Donne au modèle, et à la page, le résultat d'un appel d'outil.
    pub fn rendre(&mut self, appel: &str, contenu: &Value) {
        let (id, contenu) = (identifiant(), canon(contenu));
        self.emettre("TOOL_CALL_RESULT", json!({"messageId": id, "toolCallId": appel, "content": contenu, "role": "tool"}));
        self.messages.push(Message { id, role: "tool".into(), content: contenu, appel: Some(appel.into()), appels: Vec::new() });
    }

    /// Un appel sans résultat rendrait la conversation illisible pour le modèle.
    pub fn solder(&mut self) {
        self.attente.clear();
        let orphelins: Vec<String> = self.messages.iter().flat_map(|m| &m.appels).map(|a| a.id.clone()).filter(|id| !self.messages.iter().any(|m| m.appel.as_ref() == Some(id))).collect();
        self.messages.extend(orphelins.into_iter().map(|id| Message { id: identifiant(), role: "tool".into(), content: "arrêté avant la fin, résultat inconnu".into(), appel: Some(id), appels: Vec::new() }));
    }
}
