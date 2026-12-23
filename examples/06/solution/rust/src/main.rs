//! Client de discussion portable : flux, reprise prudente, sortie validée, deux formats d'API.
use serde::{Deserialize, Deserializer, Serialize};
use serde_json::{Value, json};
use std::collections::hash_map::RandomState;
use std::env;
use std::hash::{BuildHasher, Hasher};
use std::io::{self, BufRead, BufReader, Read, Write};
use std::num::NonZeroU16;
use std::process::ExitCode;
use std::thread;
use std::time::Duration;

const CONSIGNE: &str = "Extrais l'incident décrit par le message. Champs : service, gravite (basse, moyenne ou \
     haute), hote et port. Mets null si le message ne donne pas l'information.";

/// Passagère : réessayer peut réussir, après au moins « minimum ». Définitive : inutile d'insister.
enum Erreur {
    Passagere { message: String, minimum: Duration },
    Definitive(String),
}

impl Erreur {
    fn passagere(message: impl ToString) -> Self {
        Erreur::Passagere { message: message.to_string(), minimum: Duration::ZERO }
    }
}

/// Toute erreur de lecture ou de JSON devient passagère : « ? » fait la conversion.
impl<E: std::error::Error> From<E> for Erreur {
    fn from(erreur: E) -> Self {
        Erreur::passagere(format!("flux illisible ou coupé ({erreur})"))
    }
}

#[derive(Clone, Copy, PartialEq)]
enum Fin {
    Inconnue,
    Complet,
    Longueur,
    Refus,
}

impl Fin {
    fn nom(self) -> &'static str {
        match self {
            Fin::Inconnue => "inconnue",
            Fin::Complet => "complet",
            Fin::Longueur => "longueur",
            Fin::Refus => "refus",
        }
    }
}

/// Ce que le programme connaît d'une réponse, quel que soit le fournisseur.
struct Reponse {
    texte: String,
    fin: Fin,
    entree: u64,
    sortie: u64,
    terminee: bool,
}

#[derive(Clone, Copy)]
enum Format {
    Openai,
    Anthropic,
}

impl Format {
    fn chemin(self) -> &'static str {
        match self {
            Format::Openai => "/chat/completions",
            Format::Anthropic => "/messages",
        }
    }

    fn entetes(self, cle: &str) -> Vec<(&'static str, String)> {
        let mut entetes = vec![];
        if let Format::Anthropic = self {
            entetes.push(("anthropic-version", "2026-10-21".to_string()));
        }
        if !cle.is_empty() {
            entetes.push(match self {
                Format::Openai => ("authorization", format!("Bearer {cle}")),
                Format::Anthropic => ("x-api-key", cle.to_string()),
            });
        }
        entetes
    }

    fn corps(self, modele: &str, maximum: u64, question: &str, schema: Option<&Value>) -> Value {
        let demande = json!({"role": "user", "content": question});
        match self {
            Format::Openai => {
                let mut corps = json!({"model": modele, "max_completion_tokens": maximum, "stream": true,
                    "stream_options": {"include_usage": true}, "messages": [demande]});
                if let Some(schema) = schema {
                    corps["messages"] = json!([{"role": "system", "content": CONSIGNE}, demande]);
                    corps["response_format"] = json!({"type": "json_schema",
                        "json_schema": {"name": "sortie", "strict": true, "schema": schema}});
                }
                if let Some(effort) = variable("LLM_REASONING_EFFORT") {
                    corps["reasoning_effort"] = json!(effort);
                }
                corps
            }
            Format::Anthropic => {
                let mut corps =
                    json!({"model": modele, "max_tokens": maximum, "stream": true, "messages": [demande]});
                if let Some(schema) = schema {
                    corps["system"] = json!(CONSIGNE);
                    corps["output_config"] = json!({"format": {"type": "json_schema", "schema": schema}});
                }
                corps
            }
        }
    }

    /// Met la réponse à jour et renvoie le nouveau morceau de texte.
    fn lire(self, donnees: &str, r: &mut Reponse) -> Result<String, Erreur> {
        if donnees == "[DONE]" {
            r.terminee = true;
            return Ok(String::new());
        }
        // Lire un champ absent d'une « Value » rend null, sans erreur : pratique pour un format étranger.
        let bloc: Value = serde_json::from_str(donnees)?;
        if !bloc["error"].is_null() {
            return Err(Erreur::passagere("erreur signalée dans le flux"));
        }
        let mut morceau = "";
        match self {
            Format::Openai => {
                if let Some(entree) = bloc["usage"]["prompt_tokens"].as_u64() {
                    r.entree = entree;
                    r.sortie = bloc["usage"]["completion_tokens"].as_u64().unwrap_or(0);
                }
                let choix = &bloc["choices"][0]; // Absent du bloc de consommation.
                match choix["finish_reason"].as_str() {
                    None => {}
                    _ if r.fin == Fin::Refus => {}
                    Some("stop") => r.fin = Fin::Complet,
                    Some("length") => r.fin = Fin::Longueur,
                    Some("content_filter") => r.fin = Fin::Refus,
                    Some(_) => r.fin = Fin::Inconnue,
                }
                if choix["delta"]["refusal"].as_str().is_some_and(|t| !t.is_empty()) {
                    r.fin = Fin::Refus;
                }
                morceau = choix["delta"]["content"].as_str().unwrap_or("");
            }
            Format::Anthropic => match bloc["type"].as_str().unwrap_or("") {
                "message_start" => {
                    // Les jetons relus dans le cache sont comptés à part.
                    let usage = &bloc["message"]["usage"];
                    r.entree = ["input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens"]
                        .iter()
                        .filter_map(|nom| usage[nom].as_u64())
                        .sum();
                }
                "content_block_delta" => morceau = bloc["delta"]["text"].as_str().unwrap_or(""),
                "message_delta" => {
                    r.sortie = bloc["usage"]["output_tokens"].as_u64().unwrap_or(0);
                    r.fin = match bloc["delta"]["stop_reason"].as_str() {
                        Some("end_turn" | "stop_sequence") => Fin::Complet,
                        Some("max_tokens") => Fin::Longueur,
                        Some("refusal") => Fin::Refus,
                        _ => Fin::Inconnue,
                    };
                }
                "message_stop" => r.terminee = true,
                _ => {} // « ping » et les types inconnus sont ignorés.
            },
        }
        Ok(morceau.to_string())
    }
}

#[derive(Deserialize, Serialize)]
#[serde(rename_all = "lowercase")]
enum Gravite {
    Basse,
    Moyenne,
    Haute,
}

/// Les types portent les règles : un port nul, négatif ou trop grand ne peut pas exister.
#[derive(Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
struct Incident {
    service: String,
    gravite: Gravite,
    // Sans « deserialize_with », serde accepterait un champ Option absent.
    #[serde(deserialize_with = "present")]
    hote: Option<String>,
    #[serde(deserialize_with = "present")]
    port: Option<NonZeroU16>,
}

fn present<'de, T: Deserialize<'de>, D: Deserializer<'de>>(d: D) -> Result<Option<T>, D::Error> {
    Option::deserialize(d)
}

fn valider(texte: &str) -> Result<Incident, String> {
    // serde accepte aussi une liste à la place d'un objet : on l'exclut.
    if !texte.trim_start().starts_with('{') {
        return Err("objet JSON attendu".into());
    }
    let incident: Incident = serde_json::from_str(texte).map_err(|e| e.to_string())?;
    if incident.service.trim().is_empty() {
        return Err("service : texte non vide attendu".into());
    }
    Ok(incident)
}

fn variable(nom: &str) -> Option<String> {
    env::var(nom).ok().filter(|v| !v.is_empty())
}

fn reglage(nom: &str, defaut: u64) -> u64 {
    variable(nom).and_then(|v| v.parse().ok()).unwrap_or(defaut)
}

/// Un seul essai. Remplit « r » au fil du flux.
fn essayer(
    agent: &ureq::Agent, format: Format, base: &str, corps: &Value, afficher: bool, r: &mut Reponse,
) -> Result<(), Erreur> {
    let mut requete = agent.post(format!("{base}{}", format.chemin()));
    for (nom, valeur) in format.entetes(&variable("LLM_API_KEY").unwrap_or_default()) {
        requete = requete.header(nom, valeur);
    }
    let recue = requete.send_json(corps)?;
    let code = recue.status().as_u16();
    if code != 200 {
        let entete = |nom| recue.headers().get(nom).and_then(|v| v.to_str().ok());
        let message = format!("HTTP {code}");
        if entete("x-should-retry") == Some("false") || (code != 429 && code < 500) {
            return Err(Erreur::Definitive(message));
        }
        let secondes = entete("retry-after").and_then(|v| v.parse::<u16>().ok()).unwrap_or(0);
        return Err(Erreur::Passagere { message, minimum: Duration::from_secs(secondes.into()) });
    }
    let mut lecteur = BufReader::new(recue.into_body().into_reader());
    let mut donnees: Vec<String> = vec![];
    let mut ligne = String::new();
    // Une ligne entière contient toujours des caractères UTF-8 entiers.
    while lecteur.read_line(&mut ligne)? > 0 {
        let utile = ligne.trim_end_matches(['\r', '\n']);
        if let Some(reste) = utile.strip_prefix("data:") {
            donnees.push(reste.strip_prefix(' ').unwrap_or(reste).to_string());
        } else if utile.is_empty() && !donnees.is_empty() {
            let morceau = format.lire(&donnees.join("\n"), r)?;
            r.texte += &morceau;
            if afficher && !morceau.is_empty() {
                let mut sortie = io::stdout().lock();
                write!(sortie, "{morceau}").and_then(|()| sortie.flush())?;
            }
            if r.terminee {
                return Ok(()); // Le lecteur est détruit ici, et la connexion avec lui.
            }
            donnees.clear();
        }
        ligne.clear();
    }
    Err(Erreur::passagere("flux interrompu"))
}

/// Nombre entre 0 et 1, tiré du générateur que la bibliothèque standard utilise pour ses tables.
fn hasard() -> f64 {
    RandomState::new().build_hasher().finish() as f64 / u64::MAX as f64
}

/// Renvoie Ok(code) ou Err((code, message)).
fn principal() -> Result<u8, (u8, String)> {
    let arguments: Vec<String> = env::args().skip(1).collect();
    let chemin = match arguments.iter().map(String::as_str).collect::<Vec<_>>()[..] {
        ["discuter"] => Some(None),
        ["extraire", chemin] => Some(Some(chemin)),
        _ => None,
    };
    let format = match variable("LLM_API").as_deref() {
        None | Some("openai") => Some(Format::Openai),
        Some("anthropic") => Some(Format::Anthropic),
        Some(_) => None,
    };
    let (Some(chemin), Some(format), Some(base)) = (chemin, format, variable("LLM_BASE_URL")) else {
        return Err((2, "usage : LLM_BASE_URL=… client discuter | extraire schema.json".into()));
    };
    let schema: Option<Value> = match chemin {
        None => None,
        Some(chemin) => {
            let texte = std::fs::read_to_string(chemin).map_err(|e| (2, e.to_string()))?;
            Some(serde_json::from_str(&texte).map_err(|e| (2, e.to_string()))?)
        }
    };
    let mut question = String::new();
    io::stdin().read_to_string(&mut question).map_err(|e| (2, e.to_string()))?;
    let modele = variable("LLM_MODEL").unwrap_or("faux-llm-1".into());
    let corps = format.corps(&modele, reglage("LLM_MAX_JETONS", 4096), question.trim(), schema.as_ref());
    let agent: ureq::Agent = ureq::Agent::config_builder()
        .timeout_global(Some(Duration::from_secs(reglage("DELAI_S", 120))))
        .http_status_as_error(false)
        .build()
        .into();
    let afficher = schema.is_none();
    let essais = reglage("ESSAIS", 3);
    let mut essai = 1;
    let r = loop {
        let mut r = Reponse { texte: String::new(), fin: Fin::Inconnue, entree: 0, sortie: 0, terminee: false };
        let (message, minimum) = match essayer(&agent, format, &base, &corps, afficher, &mut r) {
            Ok(()) => break r,
            Err(Erreur::Definitive(message)) => (message, None),
            Err(Erreur::Passagere { message, minimum }) => (message, Some(minimum)),
        };
        if afficher && !r.texte.is_empty() {
            return Err((3, format!("réponse interrompue, {message}"))); // Un texte lu ne se rejoue pas.
        }
        let Some(minimum) = minimum.filter(|_| essai < essais) else { return Err((1, message)) };
        let plein = reglage("ATTENTE_MS", 500) as f64 / 1000.0 * 2f64.powi(essai as i32 - 1);
        thread::sleep(minimum.max(Duration::from_secs_f64(plein * (0.5 + hasard() / 2.0))));
        essai += 1;
    };
    eprintln!("fin={} entree={} sortie={}", r.fin.nom(), r.entree, r.sortie);
    if afficher {
        println!();
        return Ok(if r.fin == Fin::Refus { 4 } else { 0 });
    }
    if r.fin != Fin::Complet {
        return Err((4, "réponse incomplète ou refusée".into()));
    }
    let incident = valider(&r.texte).map_err(|e| (4, format!("sortie invalide, {e}")))?;
    println!("{}", serde_json::to_string(&incident).map_err(|e| (4, e.to_string()))?);
    Ok(0)
}

fn main() -> ExitCode {
    match principal() {
        Ok(code) => code.into(),
        Err((code, message)) => {
            eprintln!("\nerreur : {message}");
            code.into()
        }
    }
}
