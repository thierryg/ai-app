//! Prépare un jeu d'entraînement : une ligne annotée en entrée, une conversation ou un refus en sortie, puis un bilan.
use std::collections::{BTreeMap, HashMap, HashSet};
use std::io::{self, BufRead, Write};
use std::{env, fs, process::ExitCode};

use serde::Serialize;
use serde_json::{Map, Value, json};

const CODES: [&str; 12] = ["S1", "S2", "R1", "R2", "R3", "A1", "A2", "P1", "P2", "C1", "B1", "N0"];
const SECRETS: [&str; 6] = ["password=", "passwd=", "token=", "secret=", "api_key=", "authorization: bearer "];
const CONSIGNE: &str = "Sort one server log line. Reply with one JSON object only.";
const TOURNURES_MIN: usize = 3;

type Refus = &'static str;

struct Exemple {
    ligne: String,
    code: usize,
    cible: String,
    urgence: String,
}

#[derive(Serialize)]
struct Message<'a> {
    role: &'a str,
    content: &'a str,
}

fn simple(v: Option<&Value>) -> Result<&str, Refus> {
    match v.and_then(Value::as_str) {
        Some(s) if !s.is_empty() && !s.bytes().any(|o| o < b' ' || o == 0x7f) => Ok(s),
        _ => Err("champ"),
    }
}

fn urgence(code: &str, ligne: &str) -> &'static str {
    match code {
        "N0" => "none",
        _ if ligne.starts_with("prod-") => "high",
        _ => "low",
    }
}

/// Ce qui reste quand on retire ce qui varie : la machine, la cible et les nombres.
fn tournure(reste: &str, cible: &str) -> String {
    let texte = if cible.is_empty() { reste.to_owned() } else { reste.replace(cible, "{c}") };
    let mut sortie = String::with_capacity(texte.len());
    let mut chiffres = false;
    for c in texte.chars().map(|c| c.to_ascii_lowercase()) {
        let chiffre = c.is_ascii_digit();
        if !(chiffre && chiffres) {
            sortie.push(if chiffre { '0' } else { c });
        }
        chiffres = chiffre;
    }
    sortie
}

fn lire(octets: &[u8]) -> Result<Exemple, Refus> {
    let e: Map<String, Value> = serde_json::from_slice(octets).map_err(|_| "json")?;
    let ligne = simple(e.get("ligne"))?;
    let (_, reste) = ligne.split_once(' ').ok_or("champ")?;
    let fiche = e.get("fiche").and_then(Value::as_object).filter(|f| f.len() == 3).ok_or("champ")?;
    let [code, cible, donnee] = ["code", "target", "urgency"].map(|c| simple(fiche.get(c)));
    let (nom, cible, donnee) = (code?, cible?, donnee?);
    let code = CODES.iter().position(|c| *c == nom).ok_or("code")?;
    if donnee != urgence(nom, ligne) {
        return Err("urgence");
    }
    if !reste.contains(cible) {
        return Err("cible"); // Apprendre à recopier, jamais à inventer.
    }
    let bas = ligne.to_ascii_lowercase();
    if SECRETS.iter().any(|s| bas.contains(s)) {
        return Err("secret");
    }
    Ok(Exemple { ligne: ligne.to_owned(), code, cible: cible.to_owned(), urgence: donnee.to_owned() })
}

/// FNV-1a, 32 bits. Le hachage de Rust change à chaque lancement : les exemples changeraient de côté.
fn empreinte(texte: &str) -> u32 {
    texte.bytes().fold(0x811C_9DC5, |h, o| (h ^ u32::from(o)).wrapping_mul(0x0100_0193))
}

#[derive(Default)]
struct Tri {
    interdites: HashSet<String>,
    lignes: HashSet<String>,
    tournures: HashMap<String, (usize, i64)>,
    maximum: i64,
    parts: [u64; 2],
    exemples: [i64; 12],
    formes: [usize; 12],
}

impl Tri {
    fn garder(&mut self, octets: &[u8], numero: u64) -> Result<Value, Refus> {
        let e = lire(octets)?;
        let forme = tournure(e.ligne.split_once(' ').ok_or("champ")?.1, &e.cible);
        let (code, nombre) = self.tournures.get(&forme).copied().unwrap_or((e.code, 0));
        if self.interdites.contains(&forme) {
            return Err("fuite");
        }
        if self.lignes.contains(&e.ligne) {
            return Err("doublon");
        }
        if code != e.code {
            return Err("contradiction");
        }
        if nombre == self.maximum {
            return Err("trop");
        }
        let validation = empreinte(&forme) % 5 == 0;
        self.parts[usize::from(validation)] += 1;
        if !validation {
            self.exemples[code] += 1;
            self.formes[code] += usize::from(nombre == 0);
        }
        let reponse = format!(r#"{{"code": "{}", "target": {}, "urgency": "{}"}}"#, CODES[code], Value::from(e.cible.as_str()), e.urgence);
        let sortie = json!({"ligne": numero, "part": if validation { "validation" } else { "entrainement" }, "tournure": forme,
            "messages": [Message { role: "system", content: CONSIGNE }, Message { role: "user", content: &e.ligne }, Message { role: "assistant", content: &reponse }]});
        self.lignes.insert(e.ligne);
        self.tournures.insert(forme, (code, nombre + 1));
        Ok(sortie)
    }
}

fn du_test(chemin: Option<String>) -> Result<HashSet<String>, String> {
    let Some(chemin) = chemin.filter(|c| !c.is_empty()) else { return Ok(HashSet::new()) };
    let texte = fs::read_to_string(chemin).map_err(|e| e.to_string())?;
    texte
        .lines()
        .map(|l| {
            let e: Value = serde_json::from_str(l).map_err(|e| e.to_string())?;
            let ligne = e["ligne"].as_str().and_then(|l| l.split_once(' '));
            match (ligne, e["fiche"]["target"].as_str()) {
                (Some((_, reste)), Some(cible)) => Ok(tournure(reste, cible)),
                _ => Err("exemple de test sans ligne ou sans cible".to_owned()),
            }
        })
        .collect()
}

fn entier(nom: &str, defaut: i64) -> Result<i64, String> {
    env::var(nom).map_or(Ok(defaut), |v| v.parse().map_err(|_| format!("{nom} doit être un entier")))
}

/// Les codes dans l'ordre de la nomenclature : `serde_json` rangerait les clés par ordre alphabétique.
fn par_code(tri: &Tri) -> String {
    let codes: Vec<_> = CODES.iter().enumerate().map(|(i, c)| format!(r#""{c}":{}"#, json!({"exemples": tri.exemples[i], "tournures": tri.formes[i]}))).collect();
    format!("{{{}}}", codes.join(","))
}

fn trier() -> Result<(), String> {
    let mut tri = Tri { interdites: du_test(env::var("TEST").ok())?, maximum: entier("MAX", 20)?, ..Tri::default() };
    let minimum = entier("MIN", 10)?;
    let mut sortie = io::BufWriter::new(io::stdout().lock());
    let (mut lues, mut refus) = (0, BTreeMap::<Refus, u64>::new());
    for octets in io::stdin().lock().split(b'\n') {
        lues += 1;
        let r = tri.garder(&octets.map_err(|e| e.to_string())?, lues).unwrap_or_else(|r| {
            *refus.entry(r).or_default() += 1;
            json!({"ligne": lues, "refus": r})
        });
        writeln!(sortie, "{r}").map_err(|e| e.to_string())?;
    }
    let gardees = tri.parts[0] + tri.parts[1];
    let etat = match () {
        () if gardees == 0 => "vide",
        () if tri.exemples.iter().any(|n| *n < minimum) => "insuffisant",
        () if tri.formes.iter().any(|n| *n < TOURNURES_MIN) => "monotone",
        () => "pret",
    };
    writeln!(sortie, r#"{{"bilan":{{"lues":{lues},"gardees":{gardees},"refus":{},"entrainement":{},"validation":{},"codes":{},"etat":"{etat}"}}}}"#,
        json!(refus), tri.parts[0], tri.parts[1], par_code(&tri)).map_err(|e| e.to_string())
}

fn main() -> ExitCode {
    match trier() {
        Ok(()) => ExitCode::SUCCESS,
        Err(e) => {
            eprintln!("jeu de test ou réglage illisible : {e}");
            ExitCode::from(2)
        }
    }
}
