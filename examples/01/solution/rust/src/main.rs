//! Pose une question à un modèle par l'API « Chat Completions » et affiche la réponse.
use serde::Deserialize;
use serde_json::json;
use std::{env, fmt, process::ExitCode, time::Duration};

/// Une variante par famille d'erreur : le compilateur impose de toutes les traiter.
enum Echec {
    Usage,
    Reseau(String),
    Http(u16),
    Reponse,
}

impl Echec {
    fn code(&self) -> u8 {
        match self {
            Echec::Usage => 2,
            Echec::Reseau(_) => 3,
            Echec::Http(_) => 4,
            Echec::Reponse => 5,
        }
    }
}

impl fmt::Display for Echec {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Echec::Usage => write!(f, "usage : LLM_BASE_URL=http://hôte/v1 client \"question\""),
            Echec::Reseau(cause) => write!(f, "serveur injoignable : {cause}"),
            Echec::Http(code) => write!(f, "le serveur a répondu HTTP {code}"),
            Echec::Reponse => write!(f, "réponse inattendue du serveur"),
        }
    }
}

#[derive(Deserialize)]
struct Message {
    content: String,
}

#[derive(Deserialize)]
struct Choix {
    message: Message,
}

#[derive(Deserialize)]
struct Usage {
    prompt_tokens: u32,
    completion_tokens: u32,
}

#[derive(Deserialize)]
struct Reponse {
    choices: Vec<Choix>,
    usage: Usage,
}

fn demander(base: &str, modele: &str, cle: Option<&str>, question: &str) -> Result<(String, Usage), Echec> {
    let agent: ureq::Agent = ureq::Agent::config_builder()
        .timeout_global(Some(Duration::from_secs(30)))
        .http_status_as_error(false)
        .build()
        .into();
    let mut requete = agent.post(format!("{base}/chat/completions"));
    if let Some(cle) = cle {
        requete = requete.header("Authorization", format!("Bearer {cle}"));
    }
    let mut corps = json!({"model": modele, "messages": [{"role": "user", "content": question}]});
    if let Some(effort) = env::var("LLM_REASONING_EFFORT").ok().filter(|e| !e.is_empty()) {
        corps["reasoning_effort"] = effort.into();
    }
    let mut reponse = requete
        .send_json(corps)
        .map_err(|e| Echec::Reseau(e.to_string()))?;
    if reponse.status() != 200 {
        return Err(Echec::Http(reponse.status().as_u16()));
    }
    let contenu = reponse.body_mut().read_to_string().map_err(|e| Echec::Reseau(e.to_string()))?;
    let reponse: Reponse = serde_json::from_str(&contenu).map_err(|_| Echec::Reponse)?;
    let choix = reponse.choices.into_iter().next().ok_or(Echec::Reponse)?;
    Ok((choix.message.content, reponse.usage))
}

fn principal() -> Result<(), Echec> {
    let arguments: Vec<String> = env::args().skip(1).collect();
    let base = env::var("LLM_BASE_URL").ok().filter(|b| !b.is_empty());
    let ([question], Some(base)) = (arguments.as_slice(), base) else {
        return Err(Echec::Usage);
    };
    let modele = env::var("LLM_MODEL").unwrap_or_else(|_| "faux-llm-1".into());
    let cle = env::var("LLM_API_KEY").ok().filter(|c| !c.is_empty());
    let (texte, usage) = demander(&base, &modele, cle.as_deref(), question)?;
    println!("{texte}");
    eprintln!("jetons : {} en entrée, {} en sortie", usage.prompt_tokens, usage.completion_tokens);
    Ok(())
}

fn main() -> ExitCode {
    match principal() {
        Ok(()) => ExitCode::SUCCESS,
        Err(echec) => {
            eprintln!("erreur : {echec}");
            ExitCode::from(echec.code())
        }
    }
}
