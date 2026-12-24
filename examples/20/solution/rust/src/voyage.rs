//! Le workflow : la suite des décisions. Aucun appel réseau, aucune horloge, aucun hasard.
use crate::activites::{Action, Activites, Recherche};
use serde::{Deserialize, Serialize};
use serde_json::{Value, json};
use std::collections::BTreeMap; // Toujours le même ordre de parcours. Une HashMap en change à chaque exécution.
use std::time::Duration;
use temporalio_common::RetryPolicy;
use temporalio_macros::{workflow, workflow_methods};
use temporalio_sdk::{ActivityExecutionError, ActivityOptions, SyncWorkflowContext, WorkflowContext, WorkflowContextView, WorkflowResult};

const SEUIL: u64 = 1000;
const TOURS: usize = 6;

#[derive(Serialize, Deserialize)]
pub struct Demande {
    texte: String,
    delai_accord_s: Option<u64>,
}

#[derive(Serialize, Deserialize, Clone)]
pub struct Decision {
    #[serde(default)]
    accord: bool,
    par: Option<String>,
}

#[derive(Serialize, Deserialize)]
pub struct Rendu {
    id: String,
    etat: String,
    motif: String,
    total: u64,
}

struct Choix {
    train: String,
    hotel: String,
    nuits: u64,
    total: u64,
}

/// Ce qui empêche de continuer. L'agent n'a pas abouti, ou une activité a renoncé.
enum Obstacle {
    APreciser(&'static str),
    Echec(ActivityExecutionError),
}

impl From<ActivityExecutionError> for Obstacle {
    fn from(e: ActivityExecutionError) -> Self {
        Obstacle::Echec(e)
    }
}

fn options(delai: u64, essais: u32, attente_max: Option<Duration>) -> ActivityOptions {
    let reprise = RetryPolicy::builder().initial_interval(Duration::from_millis(200)).maximum_attempts(essais).maybe_maximum_interval(attente_max).build();
    ActivityOptions::with_start_to_close_timeout(Duration::from_secs(delai)).retry_policy(reprise).build()
}

fn court() -> ActivityOptions {
    options(5, 4, None)
}

/// Une annulation ne renonce jamais (0 : aucune limite) : sinon, il reste une chambre que personne n'occupera.
fn tenace() -> ActivityOptions {
    options(5, 0, Some(Duration::from_secs(300)))
}

#[workflow]
#[derive(Default)]
pub struct Voyage {
    etape: String,
    decision: Option<Decision>,
}

#[workflow_methods]
impl Voyage {
    #[signal]
    pub fn decider(&mut self, _ctx: &mut SyncWorkflowContext<Self>, decision: Decision) {
        self.decision.get_or_insert(decision); // La première réponse compte, les suivantes sont ignorées.
    }

    #[query]
    pub fn ou_en_est(&self, _ctx: &WorkflowContextView) -> String {
        self.etape.clone()
    }

    #[run]
    pub async fn run(ctx: &mut WorkflowContext<Self>, demande: Demande) -> WorkflowResult<Rendu> {
        let id = ctx.workflow_id().to_owned();
        let rendre = |etat: &str, motif: String, total| Ok(Rendu { id: id.clone(), etat: etat.into(), motif, total });
        let choix = match preparer(ctx, &demande.texte).await {
            Ok(choix) => choix,
            Err(Obstacle::APreciser(motif)) => return rendre("à préciser", motif.into(), 0),
            Err(Obstacle::Echec(e)) => return Err(e.into()),
        };
        if choix.total >= SEUIL {
            ctx.state_mut(|s| s.etape = "attend l'accord".into());
            let delai = Duration::from_secs(demande.delai_accord_s.unwrap_or(3 * 24 * 3600));
            temporalio_sdk::workflows::select! {
                _ = ctx.wait_condition(|s: &Self| s.decision.is_some()) => {}
                _ = ctx.timer(delai) => {}
            }
            match ctx.state(|s| s.decision.clone()) {
                None => return rendre("expiré", "personne n'a répondu".into(), choix.total),
                Some(d) if !d.accord => return rendre("refusé", format!("refus de {}", d.par.as_deref().unwrap_or("inconnu")), choix.total),
                Some(_) => {}
            }
        }
        let (etat, motif) = reserver(ctx, &id, &choix).await?;
        rendre(etat, motif, choix.total)
    }
}

/// La boucle de l'agent. Chaque appel au modèle et à un outil est une activité : aucun n'est payé deux fois.
async fn preparer(ctx: &mut WorkflowContext<Voyage>, texte: &str) -> Result<Choix, Obstacle> {
    ctx.state_mut(|s| s.etape = "l'agent prépare".into());
    let mut messages = vec![json!({"role": "user", "content": texte})];
    let mut prix = BTreeMap::new();
    for _ in 0..TOURS {
        let reponse = ctx.execute_activity(Activites::demander_modele, messages.clone(), options(60, 4, None)).await?;
        messages.push(reponse.clone());
        let appels = reponse["tool_calls"].as_array().cloned().unwrap_or_default();
        if appels.is_empty() {
            return verifier(reponse["content"].as_str().unwrap_or_default(), &prix).ok_or(Obstacle::APreciser("proposition illisible"));
        }
        for appel in appels {
            let mut trouves = vec![];
            if let Some(recherche) = lire_appel(&appel) {
                trouves = ctx.execute_activity(Activites::chercher, recherche, court()).await?;
            }
            prix.extend(trouves.iter().filter_map(|t| Some((t["ref"].as_str()?.to_owned(), t["prix"].as_u64()?))));
            messages.push(json!({"role": "tool", "tool_call_id": appel["id"], "content": Value::from(trouves).to_string()}));
        }
    }
    Err(Obstacle::APreciser("l'agent n'a pas conclu"))
}

fn lire_appel(appel: &Value) -> Option<Recherche> {
    let quoi = match appel["function"]["name"].as_str()? {
        "chercher_trains" => "trains",
        "chercher_hotels" => "hotels",
        _ => return None,
    };
    let arguments: Value = serde_json::from_str(appel["function"]["arguments"].as_str()?).ok()?;
    Some(Recherche { quoi: quoi.into(), ville: arguments["ville"].as_str()?.into() })
}

/// Le modèle propose. Les prix viennent du catalogue, jamais de sa réponse.
fn verifier(contenu: &str, prix: &BTreeMap<String, u64>) -> Option<Choix> {
    let objet: Value = serde_json::from_str(contenu.get(contenu.find('{')?..=contenu.rfind('}')?)?).ok()?;
    let (train, hotel) = (objet["train"].as_str()?, objet["hotel"].as_str()?);
    let nuits = objet["nuits"].as_u64().filter(|n| (1..=30).contains(n))?;
    let total = prix.get(train)? + nuits * prix.get(hotel)?;
    Some(Choix { train: train.into(), hotel: hotel.into(), nuits, total })
}

/// La saga : trois actions, et pour chacune son contraire, noté AVANT d'agir.
async fn reserver(ctx: &mut WorkflowContext<Voyage>, id: &str, choix: &Choix) -> Result<(&'static str, String), ActivityExecutionError> {
    ctx.state_mut(|s| s.etape = "réserve".into());
    let action = |nom: &str, corps| Action { action: nom.into(), cle: format!("{id}-{nom}"), corps };
    let etapes = [
        ("trains", json!({"ref": choix.train})),
        ("hotels", json!({"ref": choix.hotel, "nuits": choix.nuits})),
        ("paiements", json!({"montant": choix.total})),
    ];
    let mut a_defaire = vec![];
    for (nom, corps) in etapes {
        a_defaire.push(nom);
        if let Err(e) = ctx.execute_activity(Activites::faire, action(nom, corps), court()).await {
            ctx.state_mut(|s| s.etape = "annule".into());
            for nom in a_defaire.into_iter().rev() {
                ctx.execute_activity(Activites::annuler, action(nom, Value::Null), tenace()).await?;
            }
            let cause = e.cause().map_or_else(|| e.to_string(), |c| c.to_string());
            return Ok(("annulé", format!("{nom} : {cause}")));
        }
    }
    if ctx.patched("prevenir") {
        // Ajouté en version 2. Les voyages commencés avant n'ont pas cette étape.
        ctx.execute_activity(Activites::faire, action("messages", json!({"texte": "Voyage réservé"})), tenace()).await?;
    }
    Ok(("réservé", String::new()))
}
