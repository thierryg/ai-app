//! Les activités : tout ce qui touche au monde extérieur. Elles peuvent échouer, attendre, et être relancées.
use serde::{Deserialize, Serialize};
use serde_json::{Value, json};
use std::time::Duration;
use temporalio_macros::activities;
use temporalio_sdk::ApplicationFailure;
use temporalio_sdk::activities::{ActivityContext, ActivityError};

const CONSIGNE: &str = "Tu prépares un déplacement professionnel. Appelle chercher_trains, puis chercher_hotels, pour la ville demandée.
Réponds ensuite avec un seul objet JSON, sans autre texte : {\"train\": \"référence\", \"hotel\": \"référence\", \"nuits\": nombre}";

fn reglage(nom: &str, defaut: &str) -> String {
    std::env::var(nom).unwrap_or_else(|_| defaut.into())
}

fn agence() -> String {
    reglage("AGENCE", "http://127.0.0.1:8131")
}

/// Une action chez l'agence, et la clé qui la rend unique.
#[derive(Serialize, Deserialize)]
pub struct Action {
    pub action: String,
    pub cle: String,
    #[serde(default)]
    pub corps: Value,
}

#[derive(Serialize, Deserialize)]
pub struct Recherche {
    pub quoi: String,
    pub ville: String,
}

fn appeler(methode: &str, url: &str, corps: &Value, cle: &str) -> Result<Value, ActivityError> {
    // Une panne de réseau passera peut-être : l'erreur est « réessayable » par défaut.
    let passager = |e: ureq::Error| ActivityError::application(ApplicationFailure::new(e));
    let client: ureq::Agent = ureq::Agent::config_builder().timeout_global(Some(Duration::from_secs(60))).http_status_as_error(false).build().into();
    let mut reponse = match methode {
        "GET" => client.get(url).call(),
        "DELETE" => client.delete(url).header("Idempotency-Key", cle).call(),
        _ => client.post(url).header("Idempotency-Key", cle).send_json(corps),
    }
    .map_err(passager)?;
    let code = reponse.status().as_u16();
    if code == 429 || code >= 500 {
        return Err(ActivityError::application(ApplicationFailure::new(format!("code {code}"))));
    }
    if code >= 400 {
        // Le même appel donnerait toujours la même réponse : inutile de réessayer.
        return Err(ActivityError::application(ApplicationFailure::non_retryable(format!("code {code}"))));
    }
    reponse.body_mut().read_json().map_err(passager)
}

/// ureq bloque son fil pendant l'appel. On le lance à part, pour ne pas arrêter les autres tâches de Tokio.
async fn a_part(methode: &'static str, url: String, corps: Value, cle: String) -> Result<Value, ActivityError> {
    tokio::task::spawn_blocking(move || appeler(methode, &url, &corps, &cle))
        .await
        .map_err(|e| ActivityError::application(ApplicationFailure::new(e)))?
}

fn outil(nom: &str, aide: &str) -> Value {
    json!({"type": "function", "function": {"name": nom, "description": aide, "parameters": {
        "type": "object", "properties": {"ville": {"type": "string"}}, "required": ["ville"]}}})
}

/// « Hôtel » devient « H%C3%B4tel ».
fn echapper(texte: &str) -> String {
    texte.bytes().map(|o| if o.is_ascii_alphanumeric() { (o as char).to_string() } else { format!("%{o:02X}") }).collect()
}

pub struct Activites;

#[activities]
impl Activites {
    #[activity]
    pub async fn demander_modele(_ctx: ActivityContext, messages: Vec<Value>) -> Result<Value, ActivityError> {
        let mut tous = vec![json!({"role": "system", "content": CONSIGNE})];
        tous.extend(messages);
        let outils = [outil("chercher_trains", "Trains vers une ville"), outil("chercher_hotels", "Hôtels d'une ville")];
        let corps = json!({"model": reglage("MODELE", "factice"), "messages": tous, "tools": outils, "temperature": 0});
        let base = std::env::var("MODELE_URL").unwrap_or_else(|_| agence() + "/v1");
        let mut reponse = a_part("POST", format!("{base}/chat/completions"), corps, String::new()).await?;
        Ok(reponse["choices"][0]["message"].take())
    }

    #[activity]
    pub async fn chercher(_ctx: ActivityContext, r: Recherche) -> Result<Vec<Value>, ActivityError> {
        let trouves = a_part("GET", format!("{}/catalogue/{}/{}", agence(), r.quoi, echapper(&r.ville)), Value::Null, String::new()).await?;
        Ok(trouves.as_array().cloned().unwrap_or_default())
    }

    #[activity]
    pub async fn faire(_ctx: ActivityContext, a: Action) -> Result<Value, ActivityError> {
        a_part("POST", format!("{}/{}", agence(), a.action), a.corps, a.cle).await
    }

    #[activity]
    pub async fn annuler(_ctx: ActivityContext, a: Action) -> Result<Value, ActivityError> {
        a_part("DELETE", format!("{}/{}/{}", agence(), a.action, a.cle), Value::Null, a.cle).await
    }
}
