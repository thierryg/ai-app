//! Le monde où l'agent agit, le registre des décisions, et trois outils : date, identifiant, empreinte.
use crate::{Arret, prendre, refus};
use ring::digest::{SHA256, digest};
use ring::rand::{SecureRandom, SystemRandom};
use serde_json::{Value, json};
use std::collections::HashMap;
use std::fs::{self, OpenOptions};
use std::io::Write;
use std::path::PathBuf;
use std::sync::Mutex;
use std::time::{Duration, SystemTime};

/// Un objet s'écrit toujours de la même façon : serde_json range les clés par ordre alphabétique, sans espace.
pub fn canon(objet: &Value) -> String { objet.to_string() }

fn hexa(octets: &[u8]) -> String { octets.iter().map(|o| format!("{o:02x}")).collect() }
pub fn empreinte(texte: &str) -> String { hexa(digest(&SHA256, texte.as_bytes()).as_ref()) }

pub fn identifiant() -> String {
    let mut o = [0u8; 16];
    SystemRandom::new().fill(&mut o).expect("hasard du système");
    hexa(&o)
}

pub fn maintenant() -> i64 { SystemTime::UNIX_EPOCH.elapsed().map_or(0, |d| d.as_millis() as i64) }

/// Des millisecondes à l'ISO 8601, en UTC. La bibliothèque standard ne connaît pas le calendrier ; ce calcul est celui de Howard Hinnant.
pub fn iso(ms: i64) -> String {
    let (s, reste) = (ms.div_euclid(1000), ms.rem_euclid(1000));
    let z = s.div_euclid(86_400) + 719_468;
    let (ere, jour_ere) = (z.div_euclid(146_097), z.rem_euclid(146_097));
    let an_ere = (jour_ere - jour_ere / 1460 + jour_ere / 36_524 - jour_ere / 146_096) / 365;
    let jour_an = jour_ere - (365 * an_ere + an_ere / 4 - an_ere / 100);
    let m = (5 * jour_an + 2) / 153;
    let (jour, mois) = (jour_an - (153 * m + 2) / 5 + 1, if m < 10 { m + 3 } else { m - 9 });
    let t = s.rem_euclid(86_400);
    format!("{:04}-{mois:02}-{jour:02}T{:02}:{:02}:{:02}.{reste:03}Z", an_ere + ere * 400 + i64::from(mois <= 2), t / 3600, t / 60 % 60, t % 60)
}

pub struct Monde {
    base: String, client: ureq::Agent, pub outils: Vec<Value>,
    pub effet: HashMap<String, bool>, // Présent : l'outil existe. Vrai : il agit.
}

impl Monde {
    pub fn connaitre(base: &str) -> Result<Self, ureq::Error> {
        let client = ureq::Agent::from(ureq::Agent::config_builder().http_status_as_error(false).max_redirects(0).timeout_global(Some(Duration::from_secs(30))).build());
        let contrats: Vec<Value> = client.get(format!("{base}/outils")).call()?.into_body().read_json()?;
        let effet = contrats.iter().filter_map(|c| Some((c["function"]["name"].as_str()?.into(), c["effet"] == true))).collect();
        let outils = contrats.into_iter().map(|mut c| json!({"type": "function", "function": c["function"].take()})).collect();
        Ok(Monde { base: base.into(), client, outils, effet })
    }

    pub fn poster(&self, chemin: &str, corps: &Value, cle: Option<&str>) -> Result<(u16, Value), Arret> {
        let mut demande = self.client.post(format!("{}{chemin}", self.base));
        if let Some(cle) = cle {
            demande = demande.header("Idempotency-Key", cle);
        }
        let reponse = demande.send_json(corps)?;
        Ok((reponse.status().as_u16(), reponse.into_body().read_json()?))
    }

    /// Ce qui va se passer, et l'empreinte de ce que la personne aura sous les yeux.
    pub fn apercu(&self, outil: &str, arguments: &Value) -> Result<(Value, String), Arret> {
        let (code, vu) = self.poster("/apercu", &json!({"outil": outil, "arguments": arguments}), None)?;
        if code != 200 {
            return refus(422, vu["erreur"].as_str().unwrap_or("aperçu impossible"));
        }
        let marque = empreinte(&canon(&json!([outil, arguments, vu])));
        Ok((vu, marque))
    }
}

/// Un fichier où l'on ajoute seulement. Chaque ligne contient l'empreinte de la précédente.
pub struct Registre { chemin: PathBuf, precedent: Mutex<String> }

impl Registre {
    pub fn ouvrir(chemin: PathBuf) -> Self {
        let precedent = fs::read_to_string(&chemin).ok().and_then(|t| t.lines().last().map(empreinte)).unwrap_or_else(|| "0".repeat(64));
        Registre { chemin, precedent: Mutex::new(precedent) }
    }

    pub fn noter(&self, mut faits: Value) -> Result<(), Arret> {
        let mut precedent = prendre(&self.precedent);
        faits["le"] = iso(maintenant()).into();
        faits["precedent"] = precedent.as_str().into();
        let ligne = canon(&faits);
        let mut fichier = OpenOptions::new().append(true).create(true).open(&self.chemin)?;
        fichier.write_all(format!("{ligne}\n").as_bytes())?;
        fichier.sync_all()?;                                     // La décision survit à une coupure, avant toute action.
        *precedent = empreinte(&ligne);
        Ok(())
    }
}
