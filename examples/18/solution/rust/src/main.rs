//! Console d'un agent : le flux AG-UI 1.0, les accords, et le registre des décisions. Usage : console PORT
mod agent;
mod fil;
mod http;
mod monde;

use fil::Fil;
use http::Requete;
use monde::{Monde, Registre, canon};
use serde::Deserialize;
use serde_json::{Value, json};
use std::collections::HashMap;
use std::net::TcpListener;
use std::path::PathBuf;
use std::sync::{Arc, Mutex, MutexGuard, PoisonError};
use std::time::Duration;
use std::{env, fs, io};

pub const VERSION: &str = "1.0";
const CORPS_MAX: usize = 200_000;

/// Pourquoi une demande ou une exécution s'arrête.
pub enum Arret {
    Refus(u16, String), // Une raison à montrer, et le code HTTP qui va avec.
    Annule,
    Panne(String),      // Pour le journal du serveur seulement.
}

pub fn refus<T>(code: u16, raison: impl Into<String>) -> Result<T, Arret> { Err(Arret::Refus(code, raison.into())) }

impl<E: std::error::Error> From<E> for Arret {
    fn from(e: E) -> Self { Arret::Panne(e.to_string()) }
}

/// Un verrou empoisonné vient d'un fil qui a paniqué : ses données restent lisibles.
pub fn prendre<T>(verrou: &Mutex<T>) -> MutexGuard<'_, T> { verrou.lock().unwrap_or_else(PoisonError::into_inner) }

pub fn reglage(nom: &str, defaut: &str) -> String { env::var(nom).ok().filter(|v| !v.is_empty()).unwrap_or_else(|| defaut.into()) }

pub fn identifiant_correct(texte: &str) -> bool {
    (1..=64).contains(&texte.len()) && texte.bytes().all(|c| c.is_ascii_alphanumeric() || c == b'-' || c == b'_')
}

#[derive(Deserialize, Clone)]
pub struct Personne { pub nom: String, droits: Vec<String> }

impl Personne {
    pub fn exiger(&self, droit: &str) -> Result<(), Arret> {
        if self.droits.iter().any(|d| d == droit) { Ok(()) } else { refus(403, format!("droit nécessaire : {droit}")) }
    }
}

pub struct Console {
    dossier: PathBuf, page: Option<PathBuf>, monde: Monde, registre: Registre, jetons: HashMap<String, Personne>, delai: Duration, seuil: i64,
    modele: String, nom: String, cle: String, fils: Mutex<HashMap<String, Arc<Fil>>>,
}

impl Console {
    pub fn fil(&self, ident: &str, creer: bool) -> Result<Arc<Fil>, Arret> {
        if !identifiant_correct(ident) {                         // Un nom de fichier vient de l'extérieur : on le contrôle avant tout.
            return refus(400, "threadId : lettres, chiffres, - et _, 64 au plus");
        }
        let mut fils = prendre(&self.fils);
        if let Some(fil) = fils.get(ident) {
            return Ok(Arc::clone(fil));
        }
        let fichier = self.dossier.join(format!("{ident}.json"));
        if !creer && !fichier.exists() {
            return refus(404, "conversation inconnue");
        }
        let fil = Arc::new(Fil::charger(ident, fichier)?);
        fils.insert(ident.into(), Arc::clone(&fil));
        Ok(fil)
    }

    /// Ce qu'il faut répondre, sauf pour les flux, qui rendent le fil à suivre.
    fn router(self: &Arc<Self>, r: &Requete) -> Result<Reponse, Arret> {
        let (methode, chemin) = (r.methode.as_str(), r.chemin.as_str());
        let fichier = match chemin { "/" => Some(("page.html", "text/html; charset=utf-8")), "/page.mjs" => Some(("page.mjs", "text/javascript")), "/vue.mjs" => Some(("vue.mjs", "text/javascript")), _ => None };
        if let (Some(page), Some((nom, genre)), "GET") = (&self.page, fichier, methode) {
            return Ok(Reponse::Corps(200, genre, fs::read(page.join(nom))?));
        }
        if (methode, chemin) == ("GET", "/sante") {
            return Ok(Reponse::objet(200, &json!({"etat": "ok"})));
        }
        let mut corps = Value::Null;
        if methode == "POST" {
            let Some(brut) = &r.corps else { return refus(413, format!("corps absent ou supérieur à {CORPS_MAX} octets")) };
            if !brut.is_empty() {
                corps = serde_json::from_slice(brut).or_else(|_| refus(400, "JSON illisible"))?;
            }
        }
        let Some(qui) = self.jetons.get(r.entete("authorization").trim_start_matches("Bearer ")) else { return refus(401, "jeton absent ou inconnu") };
        qui.exiger("lire")?;
        match (methode, chemin) {
            ("GET", "/audit") => Ok(Reponse::Corps(200, "application/x-ndjson", fs::read(self.dossier.join("audit.jsonl")).unwrap_or_default())),
            ("POST", "/agent") => self.demander(&corps, qui).map(Reponse::Flux),
            ("POST", "/apercu") => {
                qui.exiger("approuver")?;
                let outil = corps["outil"].as_str().filter(|o| self.monde.effet.get(*o) == Some(&true));
                let (Some(outil), true) = (outil, corps["arguments"].is_object()) else { return refus(400, "attendu : outil, arguments") };
                let (mut vu, empreinte) = self.monde.apercu(outil, &corps["arguments"])?;
                vu["empreinte"] = empreinte.into();
                Ok(Reponse::objet(200, &vu))
            }
            ("GET", _) => match chemin.strip_prefix("/fils/") {
                Some(ident) => self.fil(ident, false).map(Reponse::Flux),
                None => refus(404, "adresse inconnue"),
            },
            ("POST", _) => match chemin.strip_prefix("/fils/").and_then(|c| c.strip_suffix("/annuler")) {
                Some(ident) => {
                    qui.exiger("demander")?;
                    self.fil(ident, false)?.annuler()?;
                    Ok(Reponse::objet(202, &json!({"etat": "arrêt demandé"})))
                }
                None => refus(404, "adresse inconnue"),
            },
            _ => refus(404, "adresse inconnue"),
        }
    }
}

enum Reponse { Corps(u16, &'static str, Vec<u8>), Flux(Arc<Fil>) }

impl Reponse {
    fn objet(code: u16, objet: &Value) -> Self { Reponse::Corps(code, "application/json", canon(objet).into_bytes()) }
}

fn traiter(console: &Arc<Console>, r: Requete) -> io::Result<()> {
    let reponse = console.router(&r).unwrap_or_else(|arret| match arret {
        Arret::Refus(code, raison) => Reponse::objet(code, &json!({"erreur": raison})),
        _ => Reponse::objet(502, &json!({"erreur": "un service ne répond pas"})),
    });
    match reponse {
        Reponse::Corps(code, genre, corps) => r.repondre(code, &corps, genre, &[("X-Content-Type-Options", "nosniff".into()),
            ("Content-Security-Policy", "default-src 'self'; style-src 'unsafe-inline'; frame-ancestors 'none'".into())]),
        Reponse::Flux(fil) => {
            r.commencer_flux(&[("X-Accel-Buffering", "no".into())])?;
            fil.diffuser(|morceau| r.envoyer(morceau))
        }
    }
}

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let port: u16 = env::args().nth(1).ok_or("Usage : console PORT")?.parse()?;
    let dossier = PathBuf::from(env::var("DOSSIER")?);
    fs::create_dir_all(&dossier)?;
    let console = Console {
        page: env::var_os("PAGE").filter(|p| !p.is_empty()).map(PathBuf::from), monde: Monde::connaitre(&env::var("MONDE_URL")?)?, registre: Registre::ouvrir(dossier.join("audit.jsonl")),
        jetons: serde_json::from_str(&env::var("JETONS")?)?, delai: Duration::from_secs_f64(reglage("DELAI_ACCORD", "900").parse()?), seuil: reglage("SEUIL", "0").parse()?,
        modele: env::var("LLM_BASE_URL")?, nom: reglage("LLM_MODEL", "modele"), cle: reglage("LLM_API_KEY", ""), fils: Mutex::default(), dossier,
    };
    let ecoute = TcpListener::bind((reglage("ADRESSE", "127.0.0.1"), port))?;
    println!("console prête sur le port {}", ecoute.local_addr()?.port());
    http::servir(ecoute, CORPS_MAX, Arc::new(console), traiter);
    Ok(())
}
