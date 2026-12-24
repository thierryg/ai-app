//! Un journal scellé : chaque ligne contient l'empreinte de la précédente.
use std::fs::{File, OpenOptions};
use std::io::{self, BufRead, BufReader, Write};
use std::sync::Mutex;
use std::time::{SystemTime, UNIX_EPOCH};

use serde_json::{Map, Value, json};

pub struct Journal(Mutex<(File, String)>);

pub fn resume(texte: &str) -> String {
    ring::digest::digest(&ring::digest::SHA256, texte.as_bytes()).as_ref().iter().map(|o| format!("{o:02x}")).collect()
}

/// L'heure universelle, au format ISO 8601. La bibliothèque standard ne connaît que les secondes depuis 1970.
fn maintenant() -> String {
    let d = SystemTime::now().duration_since(UNIX_EPOCH).unwrap_or_default();
    let (s, z) = (d.as_secs(), (d.as_secs() / 86400) as i64 + 719_468);
    let (ere, jde) = (z / 146_097, z % 146_097);
    let ade = (jde - jde / 1460 + jde / 36_524 - jde / 146_096) / 365;
    let jda = jde - (365 * ade + ade / 4 - ade / 100);
    let mp = (5 * jda + 2) / 153;
    let (jour, mois) = (jda - (153 * mp + 2) / 5 + 1, if mp < 10 { mp + 3 } else { mp - 9 });
    let an = ade + ere * 400 + i64::from(mois <= 2);
    format!("{an:04}-{mois:02}-{jour:02}T{:02}:{:02}:{:02}.{:03}Z", s / 3600 % 24, s / 60 % 60, s % 60, d.subsec_millis())
}

impl Journal {
    pub fn ouvrir(chemin: &str) -> io::Result<Self> {
        let f = OpenOptions::new().read(true).append(true).create(true).open(chemin)?;
        let mut dernier = "0".repeat(64);
        for ligne in BufReader::new(&f).lines() {
            let v: Value = serde_json::from_str(&ligne?)?;
            dernier = v["empreinte"].as_str().ok_or(io::ErrorKind::InvalidData)?.to_string();
        }
        Ok(Journal(Mutex::new((f, dernier))))
    }

    /// En cas d'erreur, l'appelant n'agit pas : une action sans trace n'a pas lieu. Le compilateur signale un résultat ignoré.
    pub fn ecrire(&self, mut evenement: Map<String, Value>) -> io::Result<()> {
        evenement.insert("date".into(), maintenant().into());
        let texte = Value::Object(evenement).to_string();
        let mut garde = self.0.lock().unwrap();
        let empreinte = resume(&(garde.1.clone() + &texte));
        let ligne = json!({"precedent": garde.1, "evenement": texte, "empreinte": empreinte}).to_string() + "\n";
        garde.0.write_all(ligne.as_bytes())?;
        garde.1 = empreinte;
        Ok(())
    }
}
