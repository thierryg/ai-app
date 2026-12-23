//! Observatoire : choisir un acteur selon un besoin, surveiller l'état des projets.
use serde::{Deserialize, Serialize};
use std::cmp::Reverse;
use std::collections::BTreeMap;
use std::error::Error;
use std::process::ExitCode;
use std::time::{Duration, SystemTime, UNIX_EPOCH};
use std::{env, fs};

type Resultat<T> = Result<T, Box<dyn Error>>;

#[derive(Deserialize)]
struct Fiche {
    nom: String,
    couche: String,
    etat: String,
    type_licence: String,
    depot: Option<String>,
}

#[derive(Deserialize)]
struct Besoin {
    couche: String,
    licence_libre: bool,
    // BTreeMap garde les clés triées : le premier critère absent est toujours le même.
    poids: BTreeMap<String, i64>,
    notes: BTreeMap<String, BTreeMap<String, i64>>,
}

#[derive(Serialize)]
struct Retenu { nom: String, note: i64 }
#[derive(Serialize)]
struct Ecarte { nom: String, raison: String }
#[derive(Serialize, Default)]
struct Choix { retenus: Vec<Retenu>, ecartes: Vec<Ecarte> }
#[derive(Serialize)]
struct Changement { nom: String, avant: String, apres: String }
#[derive(Serialize)]
struct Deplacement { nom: String, vers: String }
#[derive(Serialize, Default)]
struct Bilan { changements: Vec<Changement>, deplaces: Vec<Deplacement>, non_verifies: Vec<String>, verifies: u32 }

#[derive(Deserialize)]
struct Depot { full_name: String, archived: bool, pushed_at: String }

/// Ce que la forge nous apprend. « Inconnu » est un cas à part entière, impossible à oublier.
enum Reponse { Trouve(Depot), Introuvable, Refus, Inconnu }

/// Note en centièmes, ou raison de l'écart.
fn evaluer(fiche: &Fiche, besoin: &Besoin, total: i64) -> Result<i64, String> {
    if ["archivé", "arrêté", "introuvable"].contains(&fiche.etat.as_str()) {
        return Err(format!("état : {}", fiche.etat));
    }
    if besoin.licence_libre && fiche.type_licence != "libre" {
        return Err(format!("licence : {}", fiche.type_licence));
    }
    let notes = besoin.notes.get(&fiche.nom);
    let mut somme = 0;
    for (critere, poids) in &besoin.poids {
        let note = notes.and_then(|n| n.get(critere)).ok_or_else(|| format!("note absente : {critere}"))?;
        somme += poids * note;
    }
    Ok((200 * somme + total) / (2 * total))
}

fn choisir(fiches: Vec<Fiche>, besoin: &Besoin) -> Resultat<(Choix, u8)> {
    let total: i64 = besoin.poids.values().sum();
    if total <= 0 {
        return Err("la somme des poids doit être positive".into());
    }
    let mut choix = Choix::default();
    for fiche in fiches.into_iter().filter(|f| f.couche == besoin.couche) {
        match evaluer(&fiche, besoin, total) {
            Ok(note) => choix.retenus.push(Retenu { nom: fiche.nom, note }),
            Err(raison) => choix.ecartes.push(Ecarte { nom: fiche.nom, raison }),
        }
    }
    choix.retenus.sort_by(|a, b| (Reverse(a.note), &a.nom).cmp(&(Reverse(b.note), &b.nom)));
    let code = u8::from(choix.retenus.is_empty());
    Ok((choix, code))
}

fn interroger(agent: &ureq::Agent, base: &str, depot: &str, jeton: &str) -> Reponse {
    let mut demande = agent.get(format!("{base}/repos/{depot}"))
        .header("User-Agent", "observatoire").header("Accept", "application/vnd.github+json");
    if !jeton.is_empty() {
        demande = demande.header("Authorization", format!("Bearer {jeton}"));
    }
    match demande.call() {
        Ok(mut reponse) => reponse.body_mut().read_json().map_or(Reponse::Inconnu, Reponse::Trouve),
        Err(ureq::Error::StatusCode(404)) => Reponse::Introuvable,
        Err(ureq::Error::StatusCode(403 | 429)) => Reponse::Refus,
        Err(_) => Reponse::Inconnu,
    }
}

/// Nombre de jours depuis le 1er janvier 1970, pour une date « AAAA-MM-JJ… » du calendrier grégorien.
fn jours(date: &str) -> Resultat<i64> {
    let mut parties = date.get(..10).ok_or("date trop courte")?.split('-').map(str::parse::<i64>);
    let mut suivant = || parties.next().ok_or("date incomplète")?.map_err(Box::<dyn Error>::from);
    let (annee, mois, jour) = (suivant()?, suivant()?, suivant()?);
    // L'année commence en mars : le 29 février devient le dernier jour, donc sans effet sur les autres.
    let (a, m) = if mois > 2 { (annee, mois - 3) } else { (annee - 1, mois + 9) };
    Ok(365 * a + a / 4 - a / 100 + a / 400 + (153 * m + 2) / 5 + jour - 1 - 719_468)
}

fn veiller(fiches: Vec<Fiche>, base: &str, jeton: &str, jour: i64, seuil: i64) -> Resultat<(Bilan, u8)> {
    let agent: ureq::Agent = ureq::Agent::config_builder().timeout_global(Some(Duration::from_secs(10))).build().into();
    let mut bilan = Bilan::default();
    let mut quota_epuise = false;
    for fiche in fiches {
        let Some(depot) = fiche.depot.as_deref().and_then(|d| d.strip_prefix("https://github.com/")) else { continue };
        let reponse = if quota_epuise { Reponse::Refus } else { interroger(&agent, base, depot, jeton) };
        let apres = match reponse {
            Reponse::Trouve(d) => {
                if !d.full_name.eq_ignore_ascii_case(depot) {
                    bilan.deplaces.push(Deplacement { nom: fiche.nom.clone(), vers: d.full_name });
                }
                if d.archived { "archivé" } else if jour - jours(&d.pushed_at)? > seuil { "peu actif" } else { "actif" }
            }
            Reponse::Introuvable => "introuvable",
            Reponse::Refus | Reponse::Inconnu => {
                quota_epuise |= matches!(reponse, Reponse::Refus);
                bilan.non_verifies.push(fiche.nom);
                continue;
            }
        };
        bilan.verifies += 1;
        if apres != fiche.etat {
            bilan.changements.push(Changement { nom: fiche.nom, avant: fiche.etat, apres: apres.into() });
        }
    }
    let code = if !bilan.changements.is_empty() { 1 } else if !bilan.non_verifies.is_empty() { 3 } else { 0 };
    Ok((bilan, code))
}

fn lire<T: serde::de::DeserializeOwned>(chemin: &str) -> Resultat<T> {
    Ok(serde_json::from_str(&fs::read_to_string(chemin)?)?)
}

fn variable(nom: &str, defaut: &str) -> String {
    env::var(nom).ok().filter(|v| !v.is_empty()).unwrap_or_else(|| defaut.into())
}

fn principal(arguments: &[&str]) -> Resultat<u8> {
    let (texte, code) = match arguments {
        ["choisir", catalogue, besoin] => {
            let (choix, code) = choisir(lire(catalogue)?, &lire(besoin)?)?;
            (serde_json::to_string_pretty(&choix)?, code)
        }
        ["veiller", catalogue] => {
            let jour = match env::var("AUJOURD_HUI") {
                Ok(date) if !date.is_empty() => jours(&date)?,
                _ => (SystemTime::now().duration_since(UNIX_EPOCH)?.as_secs() / 86_400) as i64,
            };
            let (bilan, code) = veiller(lire(catalogue)?, &variable("GITHUB_API", "https://api.github.com"),
                                        &variable("GITHUB_TOKEN", ""), jour, variable("SEUIL_JOURS", "180").parse()?)?;
            (serde_json::to_string_pretty(&bilan)?, code)
        }
        _ => return Err("usage : observatoire choisir CATALOGUE BESOIN | veiller CATALOGUE".into()),
    };
    println!("{texte}");
    Ok(code)
}

fn main() -> ExitCode {
    let arguments: Vec<String> = env::args().skip(1).collect();
    let vues: Vec<&str> = arguments.iter().map(String::as_str).collect();
    match principal(&vues) {
        Ok(code) => code.into(),
        Err(erreur) => {
            eprintln!("{erreur}");
            ExitCode::from(2)
        }
    }
}
