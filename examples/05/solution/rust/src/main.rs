//! Banc de mesure d'un serveur de modèles : temps du premier jeton et débit.
use serde::{Deserialize, Serialize};
use serde_json::{Value, json};
use std::collections::BTreeMap;
use std::error::Error;
use std::io::{self, BufRead, BufReader};
use std::process::ExitCode;
use std::sync::atomic::{AtomicUsize, Ordering};
use std::time::{Duration, Instant};
use std::{env, thread};

#[derive(Deserialize)]
struct Demande {
    modele: String,
    prompt: String,
    max_jetons: u32,
    passages: usize,
    chauffe: usize,          // Non signé : un nombre négatif est refusé dès la lecture.
    simultanees: usize,
    #[serde(default = "deux_minutes")]
    delai_s: f64,
}

fn deux_minutes() -> f64 { 120.0 }

struct Mesure { ttft_ms: f64, jetons: u64, debit: Option<f64> }

#[derive(Serialize)]
struct Resume { mediane: f64, min: f64, max: f64 }

#[derive(Serialize)]
struct Bilan { reussies: usize, echecs: BTreeMap<String, u32>, ttft_ms: Option<Resume>, debit: Option<Resume>, debit_total: f64 }

/// Une mesure, ou la raison pour laquelle elle ne compte pas.
fn mesurer(agent: &ureq::Agent, url: &str, corps: &Value) -> Result<Mesure, String> {
    let debut = Instant::now();                          // Horloge monotone : l'heure du système peut reculer.
    let reponse = agent.post(url).send_json(corps).map_err(|e| raison(&e).to_string())?;
    if reponse.status() != 200 {
        return Err(format!("http_{}", reponse.status().as_u16()));
    }
    let (mut premier, mut dernier, mut jetons) = (None, debut, 0);
    let mut lignes = BufReader::new(reponse.into_body().into_reader()).lines();
    loop {
        let ligne = match lignes.next() {
            None => return Err("coupure".into()),        // Le flux s'est vidé sans jamais montrer [DONE].
            Some(ligne) => ligne.map_err(|e| e.get_ref().and_then(|i| i.downcast_ref()).map_or("coupure", raison).to_string())?,
        };
        let Some(donnee) = ligne.strip_prefix("data:").map(str::trim) else { continue };
        if donnee == "[DONE]" {
            break;
        }
        let bloc: Value = serde_json::from_str(donnee).map_err(|_| "coupure")?;
        jetons = bloc["usage"]["completion_tokens"].as_u64().unwrap_or(jetons);
        for choix in bloc["choices"].as_array().into_iter().flatten() {
            let rempli = |nom: &str| choix["delta"][nom].as_str().is_some_and(|t| !t.is_empty());
            if ["content", "reasoning_content", "reasoning"].into_iter().any(rempli) {   // Le premier bloc ne porte souvent que le rôle.
                dernier = Instant::now();
                premier.get_or_insert(dernier);
            }
        }
    }
    let premier = premier.filter(|_| jetons > 0).ok_or("vide")?;
    let ecriture = (dernier - premier).as_secs_f64();
    Ok(Mesure { ttft_ms: (premier - debut).as_secs_f64() * 1000.0, jetons,
                debit: (jetons > 1 && ecriture > 0.0).then(|| (jetons - 1) as f64 / ecriture) })
}

fn raison(erreur: &ureq::Error) -> &'static str {
    if matches!(erreur, ureq::Error::Timeout(_)) { "delai" } else { "coupure" }
}

fn resumer(mut v: Vec<f64>) -> Option<Resume> {
    v.sort_by(f64::total_cmp);                           // Un flottant n'a pas d'ordre total, à cause de NaN : on choisit la comparaison.
    Some(Resume { min: *v.first()?, max: *v.last()?, mediane: (v[(v.len() - 1) / 2] + v[v.len() / 2]) / 2.0 })
}

fn banc(url: &str, d: &Demande) -> Bilan {
    let agent: ureq::Agent = ureq::Agent::config_builder().timeout_global(Some(Duration::from_secs_f64(d.delai_s)))
        .http_status_as_error(false).max_idle_connections(0).build().into();
    let corps = json!({"model": d.modele, "max_tokens": d.max_jetons, "temperature": 0, "stream": true,
                       "stream_options": {"include_usage": true}, "messages": [{"role": "user", "content": d.prompt}]});
    for _ in 0..d.chauffe {
        let _ = mesurer(&agent, url, &corps);            // Jamais comptée, même ratée.
    }
    let suivant = AtomicUsize::new(0);
    let debut = Instant::now();
    // thread::scope garantit que tous les fils sont finis à la sortie : ils peuvent donc emprunter nos variables.
    let issues: Vec<_> = thread::scope(|portee| {
        let clients: Vec<_> = (0..d.simultanees.min(d.passages)).map(|_| portee.spawn(|| {
            let mut miennes = Vec::new();
            while suivant.fetch_add(1, Ordering::Relaxed) < d.passages {
                miennes.push(mesurer(&agent, url, &corps));
            }
            miennes
        })).collect();
        clients.into_iter().flat_map(|c| c.join().expect("un client a paniqué")).collect()
    });
    let duree = debut.elapsed().as_secs_f64();
    let mut echecs = BTreeMap::new();
    let mut mesures = Vec::new();
    for issue in issues {
        match issue {
            Ok(mesure) => mesures.push(mesure),
            Err(raison) => *echecs.entry(raison).or_insert(0) += 1,
        }
    }
    Bilan {
        reussies: mesures.len(), echecs, debit_total: mesures.iter().map(|m| m.jetons).sum::<u64>() as f64 / duree,
        ttft_ms: resumer(mesures.iter().map(|m| m.ttft_ms).collect()), debit: resumer(mesures.iter().filter_map(|m| m.debit).collect()),
    }
}

fn lire() -> Result<(String, Demande), Box<dyn Error>> {
    let d: Demande = serde_json::from_reader(io::stdin())?;
    if d.passages.min(d.simultanees) < 1 || d.max_jetons < 1 || !(d.delai_s > 0.0 && d.delai_s < 1e6) {
        return Err("nombres invalides".into());
    }
    Ok((format!("{}/chat/completions", env::var("LLM_BASE_URL")?.trim_end_matches('/')), d))
}

fn main() -> ExitCode {
    match lire() {
        Ok((url, demande)) => {
            let bilan = banc(&url, &demande);
            println!("{}", json!(bilan));
            ExitCode::from(u8::from(bilan.reussies == 0))
        }
        Err(erreur) => {
            eprintln!("demande invalide : {erreur}");
            ExitCode::from(2)
        }
    }
}
