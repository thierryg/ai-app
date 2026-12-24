//! La mémoire d'un agent, dans un seul fichier SQLite : conversations, missions reprenables, faits datés, effacement.
//!
//! memoire base.sqlite      une opération JSON par ligne en entrée, une réponse JSON par ligne en sortie
mod sqlite;

use serde::Deserialize;
use serde_json::{Map, Value, json};
use sqlite::{Base, Valeur};
use std::cmp::Reverse;
use std::collections::BTreeSet;
use std::env;
use std::io::{self, BufRead, Write};
use std::process::ExitCode;
use std::time::Duration;

const SCHEMA: &str = "
PRAGMA journal_mode = WAL;
PRAGMA synchronous = FULL;   -- Une ligne validée survit à une coupure de courant.
PRAGMA secure_delete = ON;   -- Effacer remplit de zéros, au lieu de marquer « libre ».
CREATE TABLE IF NOT EXISTS messages (utilisateur TEXT, fil TEXT, numero INTEGER, role TEXT, texte TEXT, jour INTEGER, PRIMARY KEY (utilisateur, fil, numero));
CREATE TABLE IF NOT EXISTS resumes  (utilisateur TEXT, fil TEXT, jusqua INTEGER, texte TEXT, PRIMARY KEY (utilisateur, fil));
CREATE TABLE IF NOT EXISTS faits    (utilisateur TEXT, sujet TEXT, valeur TEXT, source TEXT, debut INTEGER, fin INTEGER, PRIMARY KEY (utilisateur, sujet, debut));
CREATE TABLE IF NOT EXISTS etapes   (utilisateur TEXT, mission TEXT, numero INTEGER, appel TEXT, resultat TEXT, PRIMARY KEY (utilisateur, mission, numero));";
const TABLES: [&str; 4] = ["messages", "resumes", "faits", "etapes"];

/// Une variante par opération, avec exactement ses champs. Une demande incomplète ne passe pas la lecture.
#[derive(Deserialize)]
#[serde(tag = "op", rename_all = "lowercase")]
enum Demande {
    Ecrire { utilisateur: String, fil: String, role: String, texte: String, jour: i64 },
    Resumer { utilisateur: String, fil: String, jusqua: i64, texte: String },
    Contexte { utilisateur: String, fil: String, octets: i64 },
    Retenir { utilisateur: String, sujet: String, valeur: String, source: String, jour: i64 },
    Rappeler { utilisateur: String, question: String, jour: i64, limite: usize },
    Mission { utilisateur: String, mission: String, etapes: Vec<Value> },
    Expirer { jour: i64, duree: i64 },
    Effacer { utilisateur: String },
}

const OPERATIONS: [&str; 8] = ["ecrire", "resumer", "contexte", "retenir", "rappeler", "mission", "expirer", "effacer"];

#[derive(Deserialize)]
struct Etape { outil: String, arguments: Map<String, Value> }

enum Echec {
    Refus(&'static str),             // Une réponse du métier, montrée à l'appelant.
    Base(sqlite::Erreur),            // Une base en erreur ne se devine pas : on s'arrête.
}
impl From<sqlite::Erreur> for Echec { fn from(e: sqlite::Erreur) -> Self { Echec::Base(e) } }
use Echec::Refus;

type Resultat = Result<Value, Echec>;

/// Les paramètres d'une requête : textes et entiers mêlés.
macro_rules! valeurs { ($($v:expr),*) => { &[$(Valeur::from($v)),*] } }

// ---- Conversations ----

fn ecrire(b: &Base, qui: &str, fil: &str, role: &str, texte: &str, jour: i64) -> Resultat {
    b.transaction(|| {
        // Les messages résumés ont pu être oubliés : on ne réutilise pas leur numéro.
        let numero = b.demander("SELECT max(coalesce((SELECT max(numero) FROM messages WHERE utilisateur = ?1 AND fil = ?2), 0),
            coalesce((SELECT jusqua FROM resumes WHERE utilisateur = ?1 AND fil = ?2), 0)) + 1", valeurs![qui, fil])?[0][0].entier();
        b.changer("INSERT INTO messages VALUES (?, ?, ?, ?, ?, ?)", valeurs![qui, fil, numero, role, texte, jour])?;
        Ok(json!({"numero": numero}))
    })
}

fn resumer(b: &Base, qui: &str, fil: &str, jusqua: i64, texte: &str) -> Resultat {
    b.changer("INSERT INTO resumes VALUES (?, ?, ?, ?) ON CONFLICT DO UPDATE SET jusqua = excluded.jusqua, texte = excluded.texte", valeurs![qui, fil, jusqua, texte])?;
    Ok(json!({"resume": true}))
}

/// Le résumé d'abord, puis les derniers messages entiers qui tiennent dans la place restante.
fn contexte(b: &Base, qui: &str, fil: &str, octets: i64) -> Resultat {
    let trouve = b.demander("SELECT jusqua, texte FROM resumes WHERE utilisateur = ? AND fil = ?", valeurs![qui, fil])?;
    let (jusqua, resume) = trouve.first().map_or((0, ""), |l| (l[0].entier(), l[1].texte()));
    let lignes = b.demander("SELECT numero, role, texte FROM messages WHERE utilisateur = ? AND fil = ? AND numero > ? ORDER BY numero DESC", valeurs![qui, fil, jusqua])?;
    if lignes.is_empty() && resume.is_empty() {
        return Err(Refus("fil inconnu"));                     // Même réponse pour le fil d'un autre : ne rien révéler.
    }
    let mut place = octets - resume.len() as i64;                // len() compte des octets : c'est ce que l'on veut.
    let mut gardes: Vec<Value> = lignes.iter().map_while(|l| {
        place -= l[2].texte().len() as i64;
        (place >= 0).then(|| json!({"numero": l[0].entier(), "role": l[1].texte(), "texte": l[2].texte()}))
    }).collect();
    gardes.reverse();
    Ok(json!({"resume": resume, "laisses": lignes.len() - gardes.len(), "messages": gardes}))
}

// ---- Faits datés ----

/// Un fait n'est jamais écrasé : l'ancien reçoit une date de fin. Un fait arrivé en retard prend sa place dans le passé.
fn retenir(b: &Base, qui: &str, sujet: &str, valeur: &str, source: &str, jour: i64) -> Resultat {
    b.transaction(|| {
        let avant = b.demander("SELECT debut, valeur, source FROM faits WHERE utilisateur = ? AND sujet = ? AND debut <= ? ORDER BY debut DESC LIMIT 1", valeurs![qui, sujet, jour])?;
        let mut effet = "nouveau";
        if let Some(l) = avant.first() {
            if l[1].texte() == valeur {
                return Ok(json!({"effet": "deja su"}));
            }
            if l[2].texte() == "utilisateur" && source != "utilisateur" {
                return Ok(json!({"effet": "refuse"}));           // Une page web ne corrige pas ce que la personne a dit elle-même.
            }
            b.changer("UPDATE faits SET fin = ? WHERE utilisateur = ? AND sujet = ? AND debut = ?", valeurs![jour, qui, sujet, l[0].entier()])?;
            effet = "remplace";
        }
        b.changer("INSERT INTO faits VALUES (?1, ?2, ?3, ?4, ?5, (SELECT min(debut) FROM faits WHERE utilisateur = ?1 AND sujet = ?2 AND debut > ?5))
            ON CONFLICT DO UPDATE SET valeur = excluded.valeur, source = excluded.source, fin = excluded.fin", valeurs![qui, sujet, valeur, source, jour])?;
        Ok(json!({"effet": effet}))
    })
}

/// Les mots d'au moins quatre octets, sans doublon. Seules les majuscules sans accent sont réduites.
fn mots(texte: &str) -> BTreeSet<String> {
    texte.to_ascii_lowercase().split(|c: char| c.is_ascii() && !c.is_ascii_alphanumeric()).filter(|m| m.len() >= 4).map(String::from).collect()
}

/// Les faits vrais ce jour-là, qui partagent un mot avec la question. Jamais ceux d'un autre utilisateur.
fn rappeler(b: &Base, qui: &str, question: &str, jour: i64, limite: usize) -> Resultat {
    let question = mots(question);
    let lignes = b.demander("SELECT sujet, valeur, source, debut FROM faits WHERE utilisateur = ? AND debut <= ? AND (fin IS NULL OR fin > ?)", valeurs![qui, jour, jour])?;
    let mut trouves: Vec<_> = lignes.iter().filter_map(|l| {
        let communs = question.intersection(&mots(&format!("{} {}", l[0].texte(), l[1].texte()))).count();
        (communs > 0).then(|| (Reverse(communs), Reverse(l[3].entier()), l[0].texte(), l))
    }).collect();
    trouves.sort_by(|x, y| (x.0, x.1, x.2).cmp(&(y.0, y.1, y.2)));
    let souvenirs: Vec<Value> = trouves.iter().take(limite)
        .map(|(.., l)| json!({"sujet": l[0].texte(), "valeur": l[1].texte(), "source": l[2].texte(), "depuis": l[3].entier()})).collect();
    Ok(json!({"souvenirs": souvenirs}))
}

// ---- Missions reprenables ----

/// Encode tout, sauf les lettres, les chiffres et quatre signes. Sans cela, « a/b » et « c » vaudraient « a » et « b/c ».
fn encoder(texte: &str) -> String {
    texte.bytes().map(|o| if o.is_ascii_alphanumeric() || b"-._~".contains(&o) { char::from(o).to_string() } else { format!("%{o:02X}") }).collect()
}

fn appeler(agent: &ureq::Agent, etape: &Etape, cle: &str) -> Resultat {
    let url = format!("{}/outils/{}", env::var("OUTILS_URL").unwrap_or_default(), encoder(&etape.outil));
    agent.post(url).header("Idempotency-Key", cle).send_json(&etape.arguments).and_then(|mut r| r.body_mut().read_json()).map_err(|_| Refus("outil injoignable"))
}

/// L'intention est écrite AVANT l'action, le résultat APRÈS. Entre les deux, une coupure laisse une étape douteuse :
/// on la redemande, avec la même clé.
fn mission(b: &Base, agent: &ureq::Agent, qui: &str, nom: &str, etapes: &[Value]) -> Resultat {
    let (mut executees, mut reprises, mut resultats) = (0, 0, Vec::new());
    for (numero, brut) in (1_i64..).zip(etapes) {
        let etape = Etape::deserialize(brut).map_err(|_| Refus("demande invalide"))?;
        let appel = brut.to_string();                            // Les clés d'une Map de serde_json sont triées : texte toujours identique.
        let connue = b.demander("SELECT appel, resultat FROM etapes WHERE utilisateur = ? AND mission = ? AND numero = ?", valeurs![qui, nom, numero])?;
        match connue.first() {
            Some(l) if l[0].texte() != appel => return Err(Refus("cette mission existe déjà, avec d'autres étapes")),
            Some(l) if l[1] != Valeur::Nul => {
                resultats.push(serde_json::from_str(l[1].texte()).unwrap_or(Value::Null));
                continue;
            }
            Some(_) => reprises += 1,
            None => { b.changer("INSERT INTO etapes VALUES (?, ?, ?, ?, NULL)", valeurs![qui, nom, numero, appel.as_str()])?; }
        }
        let resultat = appeler(agent, &etape, &format!("{}/{}/{numero}", encoder(qui), encoder(nom)))?;
        b.changer("UPDATE etapes SET resultat = ? WHERE utilisateur = ? AND mission = ? AND numero = ?", valeurs![resultat.to_string().as_str(), qui, nom, numero])?;
        executees += 1;
        resultats.push(resultat);
    }
    Ok(json!({"resultats": resultats, "executees": executees, "reprises": reprises}))
}

// ---- Oublier et effacer ----

/// Toutes les tables, puis le journal de SQLite : après cela, le fichier ne contient plus un octet de cette personne.
fn effacer(b: &Base, qui: &str) -> Resultat {
    let comptes = b.transaction(|| TABLES.iter().map(|table| {
        Ok((table.to_string(), json!(b.changer(&format!("DELETE FROM {table} WHERE utilisateur = ?"), valeurs![qui])?)))
    }).collect::<Result<Map<String, Value>, Echec>>())?;
    let occupe = b.demander("PRAGMA wal_checkpoint(TRUNCATE)", &[])?[0][0].entier();
    Ok(json!({"effaces": comptes, "complet": occupe == 0}))      // Un autre programme lit encore ? Le journal garde alors des traces.
}

fn traiter(b: &Base, agent: &ureq::Agent, ligne: &str) -> Resultat {
    let brut: Value = serde_json::from_str(ligne).map_err(|_| Refus("demande invalide"))?;
    let op = brut["op"].as_str().ok_or(Refus("demande invalide"))?;
    if !OPERATIONS.contains(&op) {
        return Err(Refus("opération inconnue"));
    }
    match Demande::deserialize(&brut).map_err(|_| Refus("demande invalide"))? {
        Demande::Ecrire { utilisateur, fil, role, texte, jour } => ecrire(b, &utilisateur, &fil, &role, &texte, jour),
        Demande::Resumer { utilisateur, fil, jusqua, texte } => resumer(b, &utilisateur, &fil, jusqua, &texte),
        Demande::Contexte { utilisateur, fil, octets } => contexte(b, &utilisateur, &fil, octets),
        Demande::Retenir { utilisateur, sujet, valeur, source, jour } => retenir(b, &utilisateur, &sujet, &valeur, &source, jour),
        Demande::Rappeler { utilisateur, question, jour, limite } => rappeler(b, &utilisateur, &question, jour, limite),
        Demande::Mission { utilisateur, mission: nom, etapes } => mission(b, agent, &utilisateur, &nom, &etapes),
        // La durée de conservation vaut pour tout le monde. Les faits et les résumés restent.
        Demande::Expirer { jour, duree } => Ok(json!({"oublies": b.changer("DELETE FROM messages WHERE jour < ?", valeurs![jour - duree])?})),
        Demande::Effacer { utilisateur } => effacer(b, &utilisateur),
    }
}

fn principal() -> Result<(), String> {
    let chemin = env::args().nth(1).ok_or("usage : memoire base.sqlite")?;
    let base = Base::ouvrir(&chemin).map_err(|e| e.0)?;
    base.script(SCHEMA).map_err(|e| e.0)?;
    let agent: ureq::Agent = ureq::Agent::config_builder().timeout_global(Some(Duration::from_secs(30))).build().into();
    for ligne in io::stdin().lock().lines() {
        let reponse = match traiter(&base, &agent, &ligne.map_err(|e| e.to_string())?) {
            Ok(reponse) => reponse,
            Err(Refus(raison)) => json!({"erreur": raison}),
            Err(Echec::Base(erreur)) => return Err(erreur.0),
        };
        println!("{reponse}");
        io::stdout().flush().map_err(|e| e.to_string())?;
    }
    Ok(())
}

fn main() -> ExitCode {
    match principal() {
        Ok(()) => ExitCode::SUCCESS,
        Err(erreur) => {
            eprintln!("arrêt : {erreur}");
            ExitCode::FAILURE
        }
    }
}
