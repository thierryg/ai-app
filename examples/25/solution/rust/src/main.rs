//! Un petit opérateur GitOps : lire ce que l'on veut, regarder ce qui est, réduire l'écart. Puis recommencer.
mod cluster;
mod dossier;

use cluster::{Cluster, ETIQUETTE, Panne, Sorte, texte};
use dossier::EMPREINTE;
use serde::Serialize;
use serde_json::Value;
use std::{env, path::Path, process::ExitCode, time::Duration};

const GARDER: &str = "cursus/garder";

#[derive(Serialize, Clone, Copy, PartialEq)]
#[serde(rename_all = "snake_case")]
enum Geste { Creer, MettreAJour, Reparer, Signaler, Supprimer, Garder, Refuser, Echouer }

#[derive(Serialize, Clone, Copy, PartialEq)]
#[serde(rename_all = "snake_case")]
enum Etat { Synchro, Ecart, Erreur, Invalide, Injoignable }

#[derive(Serialize, Clone, Copy, PartialEq, Eq, PartialOrd, Ord)]
#[serde(rename_all = "snake_case")]
enum Sante { Inconnu, Sain, EnCours, Degrade } // Du meilleur au pire : le pire l'emporte.

#[derive(Serialize)]
struct Action { geste: Geste, objet: String }

#[derive(Serialize)]
struct Bilan {
    etat: Etat,
    sante: Sante,
    actions: Vec<Action>,
    #[serde(skip_serializing_if = "String::is_empty")]
    raison: String,
}

struct Operateur { cluster: Cluster, application: String, reparer: bool, elaguer: bool }

/// Tout ce que l'on demande est-il là ? Le serveur ajoute des dizaines de champs : ils ne nous regardent pas.
fn couvre(voulu: &Value, reel: &Value) -> bool {
    match (voulu, reel) {
        (Value::Object(v), Value::Object(r)) => v.iter().all(|(cle, x)| couvre(x, r.get(cle).unwrap_or(&Value::Null))),
        (Value::Array(v), Value::Array(r)) => v.len() == r.len() && v.iter().zip(r).all(|(a, b)| couvre(a, b)),
        (Value::Number(v), Value::Number(r)) => v == r || v.as_f64() == r.as_f64(),
        _ => voulu == reel,
    }
}

fn sante(o: &Value) -> Sante {
    let etat = &o["status"];
    let nombre = |cle: &str| etat[cle].as_i64().unwrap_or(0);
    let voulues = o["spec"]["replicas"].as_i64().unwrap_or(1);
    if etat["conditions"].as_array().is_some_and(|c| c.iter().any(|c| c["type"] == "Progressing" && c["status"] == "False")) {
        return Sante::Degrade;
    }
    if nombre("observedGeneration") < o["metadata"]["generation"].as_i64().unwrap_or(0) {
        return Sante::EnCours; // Cet état parle encore de la version d'avant.
    }
    let a_jour = nombre("updatedReplicas");
    if a_jour >= voulues && nombre("availableReplicas") >= voulues && nombre("replicas") <= a_jour { Sante::Sain } else { Sante::EnCours }
}

impl Operateur {
    /// Le geste fait, s'il y en a un, et la santé de l'objet.
    fn traiter(&self, sorte: Sorte, nom: &str, voulu: &Value) -> Result<(Option<Geste>, Sante), Panne> {
        let mut reel = self.cluster.lire(sorte, nom)?;
        let geste = match &reel {
            None => Some(Geste::Creer),
            Some(r) if !texte(r, "", "deletionTimestamp").is_empty() => return Ok((None, Sante::EnCours)), // Il part. On le recréera au prochain tour.
            Some(r) if texte(r, "labels", ETIQUETTE) != self.application => return Ok((Some(Geste::Refuser), Sante::Sain)), // Quelqu'un d'autre l'a créé.
            Some(r) if texte(r, "annotations", EMPREINTE) != texte(voulu, "annotations", EMPREINTE) => Some(Geste::MettreAJour), // Le dossier a changé.
            Some(r) if !couvre(voulu, r) => Some(if self.reparer { Geste::Reparer } else { Geste::Signaler }), // Le cluster a changé, pas le dossier.
            Some(_) => None,
        };
        if geste.is_some_and(|g| g != Geste::Signaler) {
            reel = Some(self.cluster.appliquer(sorte, voulu)?);
        }
        Ok((geste, reel.filter(|_| sorte == Sorte::Deployment).map_or(Sante::Sain, |r| sante(&r))))
    }

    fn retirer(&self, voulus: &dossier::Voulus, actions: &mut Vec<Action>) -> Result<(), Panne> {
        for sorte in Sorte::TOUTES.into_iter().rev() {
            for objet in self.cluster.les_notres(sorte, &self.application)? {
                let nom = texte(&objet, "", "name");
                if voulus.contains_key(&(sorte, nom.to_owned())) || !texte(&objet, "", "deletionTimestamp").is_empty() {
                    continue;
                }
                let geste = if texte(&objet, "annotations", GARDER) == "true" {
                    Geste::Garder
                } else if !self.elaguer {
                    Geste::Signaler
                } else {
                    match self.cluster.supprimer(sorte, &objet) {
                        Ok(()) => Geste::Supprimer,
                        Err(Panne::Refus(_)) => Geste::Echouer,
                        Err(panne) => return Err(panne),
                    }
                };
                actions.push(Action { geste, objet: format!("{}/{nom}", sorte.nom()) });
            }
        }
        Ok(())
    }

    fn un_tour(&self, dossier: &Path) -> Bilan {
        let voulus = match dossier::lire(dossier, &self.cluster.espace, &self.application) {
            Ok(v) => v,
            Err(raison) => return Bilan { etat: Etat::Invalide, sante: Sante::Inconnu, actions: vec![], raison },
        };
        let (mut actions, mut pire) = (vec![], Sante::Sain);
        let bloque = |a: &[Action]| a.iter().any(|a| matches!(a.geste, Geste::Refuser | Geste::Echouer));
        // Un refus concerne un objet : on le note et on passe au suivant. Une panne de réseau arrête le tour.
        let mut parcourir = || {
            for ((sorte, nom), voulu) in &voulus {
                let geste = match self.traiter(*sorte, nom, voulu) {
                    Ok((geste, sante)) => { pire = pire.max(sante); geste }
                    Err(Panne::Refus(_)) => Some(Geste::Echouer),
                    Err(panne) => return Err(panne),
                };
                actions.extend(geste.map(|geste| Action { geste, objet: format!("{}/{nom}", sorte.nom()) }));
            }
            if bloque(&actions) { Ok(()) } else { self.retirer(&voulus, &mut actions) } // On ne retire rien tant que le neuf n'est pas en place.
        };
        match parcourir() {
            Err(Panne::Refus(code)) => Bilan { etat: Etat::Erreur, sante: Sante::Inconnu, actions, raison: format!("HTTP {code}") },
            Err(Panne::Reseau(raison)) => Bilan { etat: Etat::Injoignable, sante: Sante::Inconnu, actions, raison },
            Ok(()) => {
                let etat = if bloque(&actions) { Etat::Erreur } else if actions.iter().any(|a| a.geste == Geste::Signaler) { Etat::Ecart } else { Etat::Synchro };
                Bilan { etat, sante: pire, actions, raison: String::new() }
            }
        }
    }
}

/// Bloque SIGTERM et SIGINT, puis rend une attente qui dit « vrai » dès que l'un d'eux arrive.
fn attente_ou_arret() -> impl Fn(Duration) -> bool {
    // Sûr : « signaux » est initialisé par sigemptyset avant toute lecture, et aucun autre fil n'existe encore.
    let signaux = unsafe {
        let mut s = std::mem::zeroed();
        libc::sigemptyset(&mut s);
        libc::sigaddset(&mut s, libc::SIGTERM);
        libc::sigaddset(&mut s, libc::SIGINT);
        libc::pthread_sigmask(libc::SIG_BLOCK, &s, std::ptr::null_mut());
        s
    };
    move |duree| {
        let delai = libc::timespec { tv_sec: duree.as_secs() as _, tv_nsec: duree.subsec_nanos() as _ };
        unsafe { libc::sigtimedwait(&signaux, std::ptr::null_mut(), &delai) > 0 } // Un signal arrivé pendant le tour attend ici : rien n'est perdu.
    }
}

fn main() -> Result<ExitCode, String> {
    let exige = |nom: &str| env::var(nom).map_err(|_| format!("{nom} est obligatoire"));
    let permis = |nom: &str| env::var(nom).as_deref() != Ok("0");
    let dossier = env::args_os().nth(1).ok_or("usage : reconcilier DOSSIER")?;
    let periode = env::var("PERIODE_S").unwrap_or("0".into()).parse().ok().and_then(|s| Duration::try_from_secs_f64(s).ok()).ok_or("PERIODE_S : un nombre de secondes")?;
    let arret = attente_ou_arret();
    let operateur = Operateur { cluster: Cluster::new(&exige("KUBE_URL")?, exige("ESPACE")?), application: exige("APPLICATION")?, reparer: permis("REPARER"), elaguer: permis("ELAGUER") };
    let mut derniere = String::new();
    loop {
        let bilan = operateur.un_tour(Path::new(&dossier));
        let ligne = serde_json::to_string(&bilan).map_err(|e| e.to_string())?;
        if ligne != derniere { // Un opérateur bavard n'est plus lu.
            println!("{ligne}");
            derniere = ligne;
        }
        if periode.is_zero() {
            return Ok(ExitCode::from(match bilan.etat { Etat::Synchro => 0, Etat::Ecart | Etat::Erreur => 1, Etat::Invalide => 2, Etat::Injoignable => 3 }));
        }
        if arret(periode) {
            return Ok(ExitCode::SUCCESS);
        }
    }
}
