//! Banc d'essai de prompts : évaluer une version sur des cas, comparer deux versions, décider.
use serde::de::DeserializeOwned;
use serde::{Deserialize, Serialize};
use serde_json::{Value, json};
use std::collections::BTreeMap;
use std::path::Path;
use std::process::ExitCode;
use std::str::FromStr;
use std::sync::atomic::{AtomicBool, AtomicUsize, Ordering};
use std::time::Duration;
use std::{env, fs, thread};

/// Deux sortes d'échec, deux codes de sortie : le compilateur oblige à choisir à chaque endroit.
enum Echec {
    Usage(String),       // La demande est incorrecte : rien ne doit partir vers le modèle.
    Incomplet(String),   // Le modèle n'a pas répondu à tout : pas de rapport partiel.
}
use Echec::{Incomplet, Usage};

#[derive(Deserialize)]
struct Exemple { entree: String, attendu: String }
#[derive(Deserialize)]
struct Cas { id: String, entree: String, attendu: String }
#[derive(Deserialize, Serialize)]
struct Ligne { id: String, attendu: String, obtenu: Option<String>, juste: bool }    // None devient null.
#[derive(Serialize)]
struct Bilan { version: String, reussis: usize, total: usize, hors_format: usize, jetons: u64, cas: Vec<Ligne> }
#[derive(Deserialize)]
struct Rapport { cas: Vec<Ligne> }

struct Prompt { consigne: String, etiquettes: Vec<String>, exemples: Vec<Exemple>, empreinte: String }

fn reglage<T: FromStr>(nom: &str, defaut: T) -> T {
    env::var(nom).ok().and_then(|v| v.parse().ok()).unwrap_or(defaut)
}

fn lire(chemin: &Path) -> Result<String, Echec> {
    fs::read_to_string(chemin).map_err(|e| Usage(format!("{} : {e}", chemin.display())))
}

fn lire_jsonl<T: DeserializeOwned>(chemin: &Path) -> Result<Vec<T>, Echec> {
    lire(chemin)?.lines().filter(|l| !l.trim().is_empty()).map(|l| serde_json::from_str(l).map_err(|e| Usage(e.to_string()))).collect()
}

/// Remplace {{nom}}. Une variable inconnue est une erreur, jamais un trou dans la consigne.
fn remplir(modele: &str, etiquettes: &str) -> Result<String, Echec> {
    let mut morceaux = modele.split("{{");
    let mut texte = morceaux.next().unwrap_or_default().to_string();
    for morceau in morceaux {
        match morceau.split_once("}}") {
            Some(("etiquettes", suite)) => { texte += etiquettes; texte += suite; }
            Some((nom, _)) if !nom.is_empty() && nom.chars().all(|c| c.is_alphanumeric() || c == '_') => {
                return Err(Usage(format!("variable inconnue dans la consigne : {nom}")));
            }
            _ => { texte += "{{"; texte += morceau; }
        }
    }
    Ok(texte.trim().to_string())
}

impl Prompt {
    /// Une version de prompt est un dossier. Son empreinte change dès qu'un octet change.
    fn charger(dossier: &Path) -> Result<Self, Echec> {
        let mut hache = ring::digest::Context::new(&ring::digest::SHA256);
        for nom in ["consigne.md", "exemples.jsonl", "etiquettes.txt"] {
            if let Ok(octets) = fs::read(dossier.join(nom)) {
                hache.update(format!("{nom}\n{}\n", octets.len()).as_bytes());
                hache.update(&octets);
            }
        }
        let empreinte = hache.finish().as_ref().iter().take(6).map(|o| format!("{o:02x}")).collect();
        let etiquettes: Vec<String> = lire(&dossier.join("etiquettes.txt"))?.split_whitespace().map(String::from).collect();
        let exemples = dossier.join("exemples.jsonl");
        Ok(Prompt { consigne: remplir(&lire(&dossier.join("consigne.md"))?, &etiquettes.join(", "))?, etiquettes, empreinte,
                    exemples: if exemples.exists() { lire_jsonl(&exemples)? } else { Vec::new() } })
    }

    fn messages(&self, entree: &str) -> Vec<Value> {
        let message = |role: &str, contenu: &str| json!({"role": role, "content": contenu});
        let mut liste = vec![message("system", &self.consigne)];
        for e in &self.exemples {
            liste.extend([message("user", &encadrer(&e.entree)), message("assistant", &e.attendu)]);
        }
        liste.push(message("user", &encadrer(entree)));
        liste
    }

    /// Ramène la réponse à une étiquette connue, ou None. Aucune devinette : une phrase est hors format.
    fn interpreter(&self, texte: &str) -> Option<String> {
        let mot: String = texte.trim_matches(|c: char| c.is_whitespace() || ".*\"'`«»".contains(c)).to_lowercase().chars().map(|c| match c {
            'é' | 'è' | 'ê' => 'e',
            'à' => 'a',
            'ù' | 'û' => 'u',
            'ô' => 'o',
            'î' => 'i',
            'ç' => 'c',
            autre => autre,
        }).collect();
        self.etiquettes.contains(&mot).then_some(mot)
    }
}

/// Entoure les données de balises qu'elles ne peuvent pas refermer elles-mêmes.
fn encadrer(donnees: &str) -> String {
    let bas = donnees.to_ascii_lowercase();              // Même longueur en octets : les positions restent valables.
    let mut texte = String::from("<message>\n");
    for (i, c) in donnees.char_indices() {
        if bas[i..].starts_with("<message>") || bas[i..].starts_with("</message>") { texte += "&lt;" } else { texte.push(c) }
    }
    texte + "\n</message>"
}

fn appeler(agent: &ureq::Agent, url: &str, messages: &[Value]) -> Result<(String, u64), Echec> {
    let corps = json!({"model": env::var("LLM_MODEL").unwrap_or("faux-llm-1".into()), "messages": messages, "temperature": 0, "max_completion_tokens": 16});
    let essais = reglage("ESSAIS", 3);
    for essai in 1.. {
        let mut demande = agent.post(url);
        if let Ok(cle) = env::var("LLM_API_KEY") {
            demande = demande.header("Authorization", format!("Bearer {cle}"));
        }
        let raison = match demande.send_json(&corps) {
            Ok(mut reponse) => {
                let recu: Value = reponse.body_mut().read_json().map_err(|e| Incomplet(e.to_string()))?;
                let jetons = recu["usage"]["total_tokens"].as_u64().ok_or(Incomplet("réponse sans décompte de jetons".into()))?;
                return Ok((recu["choices"][0]["message"]["content"].as_str().unwrap_or_default().to_string(), jetons));
            }
            Err(ureq::Error::StatusCode(code)) if code != 429 && code < 500 => return Err(Incomplet(format!("code {code}"))),
            Err(erreur) => erreur.to_string(),
        };
        if essai >= essais {
            return Err(Incomplet(raison));
        }
        thread::sleep(Duration::from_millis(reglage("ATTENTE_MS", 500) << (essai - 1)));
    }
    unreachable!("la boucle ne finit que par un retour")
}

fn evaluer(prompt: &Prompt, cas: &[Cas], url: &str) -> Result<Bilan, Echec> {
    let agent: ureq::Agent = ureq::Agent::config_builder().timeout_global(Some(Duration::from_secs(60))).build().into();
    let (suivant, echec) = (AtomicUsize::new(0), AtomicBool::new(false));
    let ouvrier = || -> Result<Vec<(usize, Ligne, u64)>, Echec> {
        let mut faits = Vec::new();
        while !echec.load(Ordering::Relaxed) {           // Un cas a échoué : inutile de payer les suivants.
            let i = suivant.fetch_add(1, Ordering::Relaxed);
            let Some(c) = cas.get(i) else { break };
            let (texte, jetons) = appeler(&agent, url, &prompt.messages(&c.entree)).inspect_err(|_| echec.store(true, Ordering::Relaxed))?;
            let obtenu = prompt.interpreter(&texte);
            faits.push((i, Ligne { id: c.id.clone(), attendu: c.attendu.clone(), juste: obtenu.as_ref() == Some(&c.attendu), obtenu }, jetons));
        }
        Ok(faits)
    };
    let par_fil: Vec<_> = thread::scope(|portee| {
        let fils: Vec<_> = (0..reglage("PARALLELE", 4)).map(|_| portee.spawn(ouvrier)).collect();
        fils.into_iter().map(|f| f.join().expect("un fil a paniqué")).collect()
    });
    let mut faits = Vec::new();
    for resultat in par_fil {
        faits.extend(resultat?);                         // Un seul échec remonte : jamais de rapport partiel.
    }
    faits.sort_by_key(|(i, ..)| *i);
    let jetons = faits.iter().map(|(.., j)| j).sum();
    let lignes: Vec<Ligne> = faits.into_iter().map(|(_, ligne, _)| ligne).collect();
    Ok(Bilan { version: prompt.empreinte.clone(), reussis: lignes.iter().filter(|x| x.juste).count(), total: lignes.len(),
               hors_format: lignes.iter().filter(|x| x.obtenu.is_none()).count(), jetons, cas: lignes })
}

/// Test des signes : si le changement ne valait rien, quelle chance d'un écart au moins aussi grand ?
fn probabilite(gagnes: usize, perdus: usize) -> f64 {
    let n = gagnes + perdus;
    let (mut terme, mut total) = (-(n as f64) * 2f64.ln(), 0.0);
    for k in 0..=gagnes.min(perdus) {
        total += terme.exp();
        if k < n {
            terme += ((n - k) as f64).ln() - ((k + 1) as f64).ln();
        }
    }
    f64::min(1.0, 2.0 * total)
}

fn comparer(reference: Rapport, candidat: Rapport, seuil: f64) -> Result<(Value, u8), Echec> {
    let ranger = |r: Rapport| r.cas.into_iter().map(|c| (c.id, (c.attendu, c.juste))).collect::<BTreeMap<_, _>>();    // Trié par identifiant.
    let (avant, apres) = (ranger(reference), ranger(candidat));
    if avant.is_empty() || avant.len() != apres.len() || avant.iter().any(|(id, a)| apres.get(id).is_none_or(|b| a.0 != b.0)) {
        return Err(Usage("les deux rapports ne portent pas sur les mêmes cas".into()));
    }
    let changes = |sens: bool| avant.iter().filter(|(id, a)| a.1 != sens && apres[*id].1 == sens).map(|(id, _)| id).collect::<Vec<_>>();
    let (gagnes, perdus) = (changes(true), changes(false));
    let p = probabilite(gagnes.len(), perdus.len());
    let (decision, code) = if perdus.len() > gagnes.len() {
        ("refuser", 3)                                   // La charge de la preuve revient au changement.
    } else if gagnes.len() > perdus.len() && p <= seuil {
        ("accepter", 0)
    } else {
        ("indecis", 4)
    };
    Ok((json!({"gagnes": gagnes, "perdus": perdus, "p": (p * 1e4).round() / 1e4, "decision": decision}), code))
}

fn principal() -> Result<u8, Echec> {
    let arguments: Vec<String> = env::args().skip(1).collect();
    let arguments: Vec<&str> = arguments.iter().map(String::as_str).collect();
    match (arguments.as_slice(), env::var("LLM_BASE_URL")) {
        (["evaluer", dossier, cas], Ok(base)) => {
            let bilan = evaluer(&Prompt::charger(Path::new(dossier))?, &lire_jsonl(Path::new(cas))?, &format!("{base}/chat/completions"))?;
            println!("{}", json!(bilan));
            Ok(0)
        }
        (["comparer", reference, candidat], _) => {
            let rapport = |chemin: &str| serde_json::from_str(&lire(Path::new(chemin))?).map_err(|e| Usage(e.to_string()));
            let (resultat, code) = comparer(rapport(reference)?, rapport(candidat)?, reglage("SEUIL", 0.05))?;
            println!("{resultat}");
            Ok(code)
        }
        _ => Err(Usage("usage : LLM_BASE_URL=… banc evaluer DOSSIER cas.jsonl | banc comparer reference.json candidat.json".into())),
    }
}

fn main() -> ExitCode {
    ExitCode::from(principal().unwrap_or_else(|echec| match echec {
        Usage(raison) => { eprintln!("erreur : {raison}"); 2 }
        Incomplet(raison) => { eprintln!("erreur : évaluation incomplète, {raison}"); 1 }
    }))
}
