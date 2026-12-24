//! Une équipe d'agents en A2A 1.0. « agent PORT » : un spécialiste qui lit des journaux. « superviseur » : il répartit et rassemble.
mod agent;
mod http;
mod superviseur;

use ring::rand::{SecureRandom, SystemRandom};
use serde_json::{Value, json};
use std::sync::OnceLock;
use std::time::Duration;
use std::{env, fs};

pub const VERSION: &str = "1.0";
pub const OCTETS_MAX: usize = 1 << 20;

/// Pourquoi un travail n'aboutit pas : une raison à montrer, ou une panne du réseau ou du format.
pub enum Echec { Refus(String), Panne }

impl<E: std::error::Error> From<E> for Echec {
    fn from(_: E) -> Self { Echec::Panne }
}

impl Echec {
    pub fn texte(self, panne: &str) -> String {
        match self { Echec::Refus(raison) => raison, Echec::Panne => panne.into() }
    }
}

pub fn reglage(nom: &str, defaut: &str) -> String {
    env::var(nom).unwrap_or_else(|_| defaut.into())
}

pub fn consignes() -> &'static Value {
    static LUES: OnceLock<Value> = OnceLock::new();
    LUES.get_or_init(|| serde_json::from_slice(&fs::read(reglage("CONSIGNES", "consignes.json")).expect("fichier CONSIGNES")).expect("CONSIGNES en JSON"))
}

pub fn identifiant() -> String {
    let mut o = [0u8; 16];
    SystemRandom::new().fill(&mut o).expect("hasard du système");
    (o[6], o[8]) = (o[6] & 0x0f | 0x40, o[8] & 0x3f | 0x80);     // UUID, version 4.
    let h: String = o.iter().map(|x| format!("{x:02x}")).collect();
    format!("{}-{}-{}-{}-{}", &h[..8], &h[8..12], &h[12..16], &h[16..20], &h[20..])
}

/// Un client par travail : le fermer coupe l'appel en cours, depuis n'importe quel fil.
pub fn client(secondes: u64) -> ureq::Agent {
    ureq::Agent::from(ureq::Agent::config_builder().http_status_as_error(false).max_redirects(0).timeout_global(Some(Duration::from_secs(secondes))).build())
}

pub fn envoyer(client: &ureq::Agent, url: &str, corps: Option<&Value>, entetes: &[(&str, String)]) -> Result<(u16, Value), Echec> {
    let reponse = match corps {
        Some(corps) => entetes.iter().fold(client.post(url), |demande, (nom, valeur)| demande.header(*nom, valeur)).send_json(corps)?,
        None => client.get(url).call()?,
    };
    let code = reponse.status().as_u16();
    Ok((code, reponse.into_body().with_config().limit(OCTETS_MAX as u64).read_json()?))
}

/// Rend (réponse, jetons). Avec un schéma, la réponse est déjà lue comme du JSON.
pub fn modele(client: &ureq::Agent, consigne: &str, texte: &str, schema: Option<&Value>) -> Result<(Value, i64), Echec> {
    let mut corps = json!({"model": reglage("LLM_MODEL", "faux-llm-1"), "temperature": 0, "max_tokens": 600,
                           "messages": [{"role": "system", "content": consigne}, {"role": "user", "content": texte}]});
    if let Some(schema) = schema {
        corps["response_format"] = json!({"type": "json_schema", "json_schema": {"name": "reponse", "strict": true, "schema": schema}});
    }
    let cle: Vec<_> = env::var("LLM_API_KEY").ok().filter(|c| !c.is_empty()).map(|c| ("Authorization", format!("Bearer {c}"))).into_iter().collect();
    let (code, r) = envoyer(client, &format!("{}/chat/completions", reglage("LLM_BASE_URL", "http://127.0.0.1:11434/v1")), Some(&corps), &cle)?;
    let choix = &r["choices"][0];
    if code != 200 || choix["finish_reason"] != "stop" {
        return Err(Echec::Refus("réponse du modèle inutilisable".into()));
    }
    let contenu = choix["message"]["content"].as_str().ok_or(Echec::Panne)?;
    let lu = if schema.is_some() { serde_json::from_str(contenu)? } else { contenu.into() };
    Ok((lu, r["usage"]["total_tokens"].as_i64().ok_or(Echec::Panne)?))
}

fn main() {
    let arguments: Vec<String> = env::args().collect();
    match (arguments.get(1).map(String::as_str), arguments.get(2).and_then(|p| p.parse().ok())) {
        (Some("agent"), Some(port)) => agent::servir(port),
        (Some("superviseur"), _) => superviseur::servir(),
        _ => eprintln!("Usage : equipe agent PORT | equipe superviseur"),
    }
}
