//! Juge de déploiement : promouvoir, attendre ou revenir, d'après des mesures lues sur l'entrée standard.
use serde::{Deserialize, Serialize};
use std::error::Error;
use std::io;
use std::process::ExitCode;

// Un champ absent, nul ou décimal est refusé à la lecture : ces types n'ont pas de valeur par défaut.
#[derive(Deserialize)]
struct Regles { requetes_min: i64, erreurs_max_pour_mille: i64, lenteur_max_pour_cent: i64 }
#[derive(Deserialize)]
struct Mesure { requetes: i64, echecs: i64, p95_ms: i64 }
#[derive(Deserialize)]
struct Entree { regles: Regles, en_place: Mesure, candidate: Mesure }

#[derive(Serialize, Clone, Copy)]
#[serde(rename_all = "lowercase")]
enum Decision { Promouvoir = 0, Revenir = 1, Attendre = 3 }

#[derive(Serialize)]
struct Verdict { decision: Decision, raison: &'static str }

impl Mesure {
    fn valide(&self) -> bool {
        self.echecs >= 0 && self.p95_ms >= 0 && self.echecs <= self.requetes
    }
}

impl Entree {
    fn valide(&self) -> bool {
        let r = &self.regles;
        r.requetes_min >= 1 && r.erreurs_max_pour_mille >= 0 && r.lenteur_max_pour_cent >= 100
            && self.en_place.valide() && self.candidate.valide()
    }
}

fn juger(e: &Entree) -> Verdict {
    let (r, c) = (&e.regles, &e.candidate);
    let produit = |a: i64, b: i64| i128::from(a) * i128::from(b);     // Aucun débordement possible.
    // Ces échecs suffisent déjà à dépasser la limite, même si toutes les requêtes suivantes réussissent.
    let (decision, raison) = if produit(c.echecs, 1000) > produit(r.erreurs_max_pour_mille, c.requetes.max(r.requetes_min)) {
        (Decision::Revenir, "erreurs")
    } else if c.requetes < r.requetes_min {
        (Decision::Attendre, "echantillon")
    } else if e.en_place.requetes < r.requetes_min {
        (Decision::Attendre, "reference")
    } else if produit(c.p95_ms, 100) > produit(r.lenteur_max_pour_cent, e.en_place.p95_ms) {
        (Decision::Revenir, "lenteur")
    } else {
        (Decision::Promouvoir, "sain")
    };
    Verdict { decision, raison }
}

fn principal() -> Result<Decision, Box<dyn Error>> {
    let entree: Entree = serde_json::from_reader(io::stdin())?;
    if !entree.valide() {
        return Err("champ hors limites ou incohérent".into());
    }
    let verdict = juger(&entree);
    println!("{}", serde_json::to_string(&verdict)?);
    Ok(verdict.decision)
}

fn main() -> ExitCode {
    match principal() {
        Ok(decision) => ExitCode::from(decision as u8),
        Err(erreur) => {
            eprintln!("mesures invalides : {erreur}");
            ExitCode::from(2)
        }
    }
}
