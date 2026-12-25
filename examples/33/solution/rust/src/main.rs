//! La recette d'un projet : chaque exigence a-t-elle une preuve, récente, mesurée sur la version que l'on livre ?
//! Lit le dossier en JSON sur l'entrée standard. Rend une ligne par exigence, menace et décision, puis le verdict.
use serde_json::Value;
use std::collections::HashMap;
use std::io::Read;
use std::process::ExitCode;

const GRAVE: i64 = 15; // Vraisemblance x gravité : au-delà, personne ne peut accepter seul.

type Connus<'a> = HashMap<&'static str, HashMap<&'a str, &'a Value>>;

enum Regle {
    Texte,
    TexteOuRien,
    Booleen,
    Jour,
    Entier(i64, i64),
    Parmi(&'static [&'static str]),
    Entiers,
    Textes,
}
use Regle::*;

const GLOBALES: &[(&str, Regle)] = &[("commit", Texte), ("jour", Jour), ("validite_jours", Entier(0, 3650))];
/// Pour chaque liste : ses champs, puis le champ qui désigne autre chose et la liste où le chercher.
type Genre = (&'static str, &'static [(&'static str, Regle)], &'static str, &'static str);
const GENRES: &[Genre] = &[
    ("preuves", &[("id", Texte), ("commit", Texte), ("jour", Jour), ("calcul", Parmi(&["p50", "p95", "max", "min", "somme", "part"])), ("valeurs", Entiers)], "", ""),
    ("exigences", &[("id", Texte), ("bloquante", Booleen), ("sens", Parmi(&["max", "min"])), ("seuil", Entier(0, 1_000_000_000_000_000)), ("preuve", TexteOuRien)], "preuve", "preuves"),
    ("menaces", &[("id", Texte), ("vraisemblance", Entier(1, 5)), ("gravite", Entier(1, 5)), ("exigence", TexteOuRien), ("acceptee_par", TexteOuRien)], "exigence", "exigences"),
    ("decisions", &[("id", Texte), ("ecartes", Textes), ("exigences", Textes)], "exigences", "exigences"),
];

/// Le nombre de jours depuis le 1er mars de l'an 0. Mars en tête : le 29 février tombe en fin d'année.
fn jour(v: &Value) -> Option<i64> {
    let s = v.as_str()?.as_bytes();
    if s.len() != 10 || s[4] != b'-' || s[7] != b'-' {
        return None;
    }
    let lire = |a: usize, b: usize| s[a..b].iter().try_fold(0i64, |n, c| c.is_ascii_digit().then(|| n * 10 + i64::from(c - b'0')));
    let (a, m, j) = (lire(0, 4)?, lire(5, 7)?, lire(8, 10)?);
    let bissextile = a % 4 == 0 && (a % 100 != 0 || a % 400 == 0);
    let dernier = match m {
        2 => 28 + i64::from(bissextile),
        4 | 6 | 9 | 11 => 30,
        1..=12 => 31,
        _ => return None,
    };
    if a == 0 || j < 1 || j > dernier {
        return None;
    }
    let (a, m) = if m > 2 { (a, m - 3) } else { (a - 1, m + 9) };
    Some(365 * a + a / 4 - a / 100 + a / 400 + (153 * m + 2) / 5 + j)
}

impl Regle {
    fn juste(&self, v: &Value) -> bool {
        let plein = |v: &Value| v.as_str().is_some_and(|s| !s.is_empty());
        match self {
            Texte => plein(v),
            TexteOuRien => v.is_null() || v.is_string(),
            Booleen => v.is_boolean(),
            Jour => jour(v).is_some(),
            Entier(bas, haut) => v.as_i64().is_some_and(|x| (*bas..=*haut).contains(&x)),
            Parmi(choix) => v.as_str().is_some_and(|s| choix.contains(&s)),
            Entiers => v.as_array().is_some_and(|l| !l.is_empty() && l.iter().all(|x| Entier(0, 1_000_000_000_000).juste(x))),
            Textes => v.as_array().is_some_and(|l| l.iter().all(plein)),
        }
    }
}

fn champs(o: &Value, regles: &[(&str, Regle)], ou: &str) -> Result<(), String> {
    if !o.is_object() {
        return Err(format!("champ invalide : {}", ou.trim_end_matches('.')));
    }
    match regles.iter().find(|(nom, r)| !o.get(nom).is_some_and(|v| r.juste(v))) {
        Some((nom, _)) => Err(format!("champ invalide : {ou}{nom}")),
        None => Ok(()),
    }
}

/// Le premier défaut arrête tout : un dossier mal rempli ne reçoit pas de note.
fn controler(dossier: &Value) -> Result<Connus<'_>, String> {
    if !dossier.is_object() {
        return Err("illisible".into());
    }
    champs(dossier, GLOBALES, "")?;
    let mut connus = Connus::new();
    for (nom, regles, cite, dans) in GENRES {
        let liste = dossier[nom].as_array().ok_or_else(|| format!("champ invalide : {nom}"))?;
        let mut vus = HashMap::new();
        for (i, o) in liste.iter().enumerate() {
            champs(o, regles, &format!("{nom}[{i}]."))?;
            let id = texte(o, "id");
            if vus.contains_key(id) {
                return Err(format!("double : {id}"));
            }
            let cibles = match &o[cite] {
                Value::Array(l) => l.iter().filter_map(Value::as_str).collect(),
                v => v.as_str().into_iter().collect::<Vec<_>>(),
            };
            if let Some(c) = cibles.iter().find(|c| !connus[dans].contains_key(**c)) {
                return Err(format!("inconnu : {c}"));
            }
            vus.insert(id, o);
        }
        connus.insert(nom, vus);
    }
    if connus["exigences"].is_empty() {
        return Err("aucune exigence".into());
    }
    Ok(connus)
}

fn texte<'a>(o: &'a Value, nom: &str) -> &'a str {
    o[nom].as_str().unwrap_or_default()
}
fn nombre(o: &Value, nom: &str) -> i64 {
    o[nom].as_i64().unwrap_or_default()
}
fn liste<'a>(o: &'a Value, nom: &str) -> &'a [Value] {
    o[nom].as_array().map_or(&[], Vec::as_slice)
}

fn mesurer(calcul: &str, valeurs: &[Value]) -> i64 {
    let mut v: Vec<i64> = valeurs.iter().filter_map(Value::as_i64).collect();
    v.sort_unstable();
    let n = v.len();
    let rang = match calcul {
        "somme" => return v.iter().sum(),
        "part" => return (1000 * v.iter().filter(|x| **x > 0).count() / n) as i64, // Pour mille.
        "min" => 1,
        "max" => n,
        "p50" => n.div_ceil(2),
        _ => (95 * n).div_ceil(100),
    };
    v[rang - 1]
}

/// L'état d'une exigence, la mesure, et la raison. L'ordre compte : une preuve périmée n'est pas lue.
fn juger(e: &Value, dossier: &Value, connus: &Connus) -> (&'static str, Option<i64>, String) {
    let Some(p) = e["preuve"].as_str().map(|id| connus["preuves"][id]) else {
        return ("sans preuve", None, "aucune preuve".into());
    };
    if p["commit"] != dossier["commit"] {
        return ("périmée", None, format!("mesurée sur {}", texte(p, "commit")));
    }
    let age = jour(&dossier["jour"]).unwrap_or(0) - jour(&p["jour"]).unwrap_or(0);
    let (valeurs, calcul) = (liste(p, "valeurs"), texte(p, "calcul"));
    if age < 0 {
        return ("périmée", None, "datée du futur".into());
    }
    if age > nombre(dossier, "validite_jours") {
        return ("périmée", None, format!("mesurée il y a {age} jours"));
    }
    if calcul == "p95" && valeurs.len() < 20 {
        // Sur cinq mesures, « 95 % » est simplement la plus grande.
        return ("sans preuve", None, format!("20 mesures au moins, {} reçues", valeurs.len()));
    }
    let (m, seuil) = (mesurer(calcul, valeurs), nombre(e, "seuil"));
    let (tenue, sens) = if texte(e, "sens") == "max" { (m <= seuil, "plus") } else { (m >= seuil, "moins") };
    (if tenue { "tenue" } else { "manquée" }, Some(m), format!("attendu : {seuil} au {sens}"))
}

/// Un texte JSON, guillemets compris.
fn q(s: &str) -> String {
    Value::from(s).to_string()
}

fn recevoir(dossier: &Value) -> Result<(Vec<String>, bool), String> {
    let connus = controler(dossier)?;
    let (mut lignes, mut reste, mut etats) = (vec![], vec![], HashMap::new());
    let (mut refus, mut ouvertes) = (false, 0);
    for e in liste(dossier, "exigences") {
        let (id, (etat, mesure, raison)) = (texte(e, "id"), juger(e, dossier, &connus));
        etats.insert(id, etat);
        refus |= etat == "manquée" && e["bloquante"] == true;
        let mesure = mesure.map_or("null".into(), |m| m.to_string());
        lignes.push(format!(r#"{{"exigence":{},"etat":"{etat}","mesure":{mesure},"raison":{}}}"#, q(id), q(&raison)));
        if etat != "tenue" {
            reste.push(q(id));
        }
    }
    let tenue = |id: &str| etats.get(id) == Some(&"tenue");
    for m in liste(dossier, "menaces") {
        let (id, risque) = (texte(m, "id"), nombre(m, "vraisemblance") * nombre(m, "gravite"));
        let etat = if tenue(texte(m, "exigence")) {
            "couverte"
        } else if !texte(m, "acceptee_par").is_empty() && risque < GRAVE {
            "acceptée"
        } else {
            ouvertes += 1;
            refus |= risque >= GRAVE;
            reste.push(q(id));
            "ouverte"
        };
        lignes.push(format!(r#"{{"menace":{},"risque":{risque},"etat":"{etat}"}}"#, q(id)));
    }
    for d in liste(dossier, "decisions") {
        let (id, exigences) = (texte(d, "id"), liste(d, "exigences"));
        let etat = if liste(d, "ecartes").is_empty() {
            "sans alternative"
        } else if !exigences.is_empty() && exigences.iter().all(|x| x.as_str().is_some_and(tenue)) {
            "étayée"
        } else {
            "à revoir"
        };
        lignes.push(format!(r#"{{"decision":{},"etat":"{etat}"}}"#, q(id)));
        if etat != "étayée" {
            reste.push(q(id));
        }
    }
    let verdict = if refus { "refusé" } else if reste.is_empty() { "recevable" } else { "à compléter" };
    let tenues = etats.values().filter(|x| **x == "tenue").count();
    lignes.push(format!(r#"{{"verdict":"{verdict}","tenues":{tenues},"exigences":{},"ouvertes":{ouvertes},"reste":[{}]}}"#, etats.len(), reste.join(",")));
    Ok((lignes, verdict == "recevable"))
}

fn main() -> ExitCode {
    let mut entree = Vec::new();
    let _ = std::io::stdin().read_to_end(&mut entree);
    let lu = serde_json::from_slice::<Value>(&entree).map_err(|_| "illisible".to_string());
    match lu.as_ref().map_err(Clone::clone).and_then(recevoir) {
        Ok((lignes, bon)) => {
            println!("{}", lignes.join("\n"));
            ExitCode::from(u8::from(!bon))
        }
        Err(e) => {
            println!(r#"{{"erreur":{}}}"#, q(&e));
            ExitCode::from(2)
        }
    }
}
