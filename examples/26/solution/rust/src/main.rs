//! Le service de prévision : une demande par ligne, une réponse par ligne, puis un bilan.
use std::collections::BTreeMap;
use std::io::{self, BufRead, Write};

use serde::Deserialize;
use serde_json::{Value, json};

const SEUIL: f64 = 90.0;
const HORIZON: f64 = 7.0;
const FENETRE: usize = 8;
const ROLES: [&str; 4] = ["base", "journaux", "sauvegardes", "fichiers"];
const NOMS: [&str; 10] = ["utilise", "pente_1", "pente_7", "hausse_max", "ecrit_pct", "projection", "role_base", "role_journaux", "role_sauvegardes", "role_fichiers"];
const PROJECTION: usize = 5;
const PLANCHER: f64 = 1e-4;
const ASSEZ: usize = 200;
const PSI_ALERTE: f64 = 0.25;
const REFUS_ALERTE: f64 = 0.05;

struct Mesure {
    jour: f64,
    utilise: f64,
    ecrit: f64,
}

struct Demande {
    disque: String,
    role: String,
    capacite: f64,
    m: Vec<Mesure>,
}

fn nombre(objet: &Value, cle: &str) -> Result<f64, &'static str> {
    objet.get(cle).and_then(Value::as_f64).ok_or("champ")
}

/// Du texte à une demande vérifiée. Le premier défaut trouvé est annoncé.
fn lire(ligne: &[u8]) -> Result<Demande, &'static str> {
    let d: Value = serde_json::from_slice(ligne).map_err(|_| "json")?;
    if !d.is_object() {
        return Err("json");
    }
    let texte = |cle: &str| d.get(cle).and_then(Value::as_str).ok_or("champ");
    let (disque, role) = (texte("disque")?.to_owned(), texte("role")?.to_owned());
    let capacite = nombre(&d, "capacite_gio")?;
    let mut m = d["mesures"].as_array().ok_or("champ")?.iter()
        .map(|x| Ok(Mesure { jour: nombre(x, "jour")?, utilise: nombre(x, "utilise_pct")?, ecrit: nombre(x, "ecrit_gio")? }))
        .collect::<Result<Vec<_>, &str>>()?;
    if disque.is_empty() || m.iter().any(|x| x.jour.fract() != 0.0) {
        return Err("champ");
    }
    if !ROLES.contains(&role.as_str()) {
        return Err("role");
    }
    if m.len() < FENETRE {
        return Err("historique");
    }
    m.drain(..m.len() - FENETRE);
    if m.windows(2).any(|p| p[1].jour != p[0].jour + 1.0) {
        return Err("trou");
    }
    if capacite <= 0.0 || m.iter().any(|x| !(0.0..=100.0).contains(&x.utilise) || x.ecrit < 0.0) {
        return Err("valeur");
    }
    if m.iter().all(|x| x.utilise <= 1.0) {
        return Err("unite");
    }
    Ok(Demande { disque, role, capacite, m })
}

fn variables(d: &Demande) -> [f64; NOMS.len()] {
    let ecarts = (FENETRE - 1) as f64;
    let hausses = d.m.windows(2).map(|p| p[1].utilise - p[0].utilise);
    let (premier, dernier) = (d.m[0].utilise, d.m[FENETRE - 1].utilise);
    let ecrit = d.m[1..].iter().map(|x| x.ecrit).sum::<f64>() / ecarts * 100.0 / d.capacite;
    let role = |r: usize| f64::from(u8::from(d.role == ROLES[r]));
    [dernier, dernier - d.m[FENETRE - 2].utilise, (dernier - premier) / ecarts, hausses.fold(f64::NEG_INFINITY, f64::max), ecrit,
     dernier + HORIZON * ecrit, role(0), role(1), role(2), role(3)]
}

#[derive(Deserialize)]
struct Arbre {
    variable: Vec<i64>,
    seuil: Vec<f64>,
    gauche: Vec<i64>,
    droite: Vec<i64>,
    valeur: Vec<f64>,
}

#[derive(Deserialize)]
struct Reference {
    bornes: Vec<f64>,
    parts: Vec<f64>,
}

#[derive(Deserialize)]
struct Modele {
    format: u32,
    version: String,
    variables: Vec<String>,
    depart: f64,
    pas: f64,
    seuil: f64,
    arbres: Vec<Arbre>,
    reference: BTreeMap<String, Reference>,
}

impl Modele {
    fn charger(chemin: &str) -> Result<Self, Box<dyn std::error::Error>> {
        let modele: Self = serde_json::from_slice(&std::fs::read(chemin)?)?;
        if modele.format != 1 || modele.variables != NOMS {
            return Err("ce modèle attend d'autres variables que ce programme".into());
        }
        for a in &modele.arbres {
            let taille = a.variable.len();
            if taille == 0 || [a.seuil.len(), a.gauche.len(), a.droite.len(), a.valeur.len()] != [taille; 4] {
                return Err("arbre incomplet".into());
            }
            let apres = |n: usize, suivant: i64| suivant > n as i64 && suivant < taille as i64;
            if a.variable.iter().enumerate().any(|(n, &v)| v >= NOMS.len() as i64 || (v >= 0 && !(apres(n, a.gauche[n]) && apres(n, a.droite[n])))) {
                return Err("arbre impossible".into());
            }
        }
        Ok(modele)
    }

    fn probabilite(&self, x: &[f64]) -> f64 {
        let mut somme = self.depart;
        for a in &self.arbres {
            let mut n = 0;
            while let Ok(v) = usize::try_from(a.variable[n]) {
                // scikit-learn compare des nombres de 32 bits.
                n = if f64::from(x[v] as f32) <= a.seuil[n] { a.gauche[n] } else { a.droite[n] } as usize;
            }
            somme += self.pas * a.valeur[n];
        }
        if somme >= 0.0 { 1.0 / (1.0 + (-somme).exp()) } else { somme.exp() / (1.0 + somme.exp()) }
    }
}

fn psi(attendu: &[f64], compte: &[usize], total: usize) -> f64 {
    attendu.iter().zip(compte).map(|(&part, &c)| {
        let (a, r) = (part.max(PLANCHER), (c as f64 / total as f64).max(PLANCHER));
        (r - a) * (r / a).ln()
    }).sum()
}

fn servir(modele: &Modele, mut entree: impl BufRead, mut sortie: impl Write) -> io::Result<()> {
    let (mut lues, mut acceptees, mut alertes) = (0usize, 0usize, 0usize);
    let mut refus: BTreeMap<&str, usize> = BTreeMap::new();
    let mut comptes: BTreeMap<&str, Vec<usize>> = modele.reference.iter().map(|(nom, r)| (nom.as_str(), vec![0; r.parts.len()])).collect();
    let mut ligne = Vec::new();
    while { ligne.clear(); entree.read_until(b'\n', &mut ligne)? } > 0 {
        if ligne.trim_ascii().is_empty() {
            continue;
        }
        lues += 1;
        let reponse = match lire(&ligne) {
            Err(code) => {
                *refus.entry(code).or_default() += 1;
                json!({"refus": code, "ligne": lues})
            }
            Ok(d) => {
                let x = variables(&d);
                let p = modele.probabilite(&x);
                acceptees += 1;
                alertes += usize::from(p >= modele.seuil);
                for (nom, compte) in &mut comptes {
                    let v = NOMS.iter().position(|n| n == nom).map_or(0.0, |i| x[i]);
                    compte[modele.reference[*nom].bornes.partition_point(|&b| b < v)] += 1;
                }
                json!({"disque": d.disque, "probabilite": p, "alerte": p >= modele.seuil, "regle": x[PROJECTION] >= SEUIL, "version": modele.version})
            }
        };
        writeln!(sortie, "{reponse}")?;
        sortie.flush()?;
    }
    let derive: BTreeMap<&str, f64> = if acceptees == 0 { BTreeMap::new() } else {
        comptes.iter().map(|(&nom, compte)| (nom, psi(&modele.reference[nom].parts, compte, acceptees))).collect()
    };
    let etat = match derive.values().copied().fold(0.0, f64::max) {
        _ if lues == 0 => "vide",
        _ if (lues - acceptees) as f64 > REFUS_ALERTE * lues as f64 => "contrat",
        _ if acceptees < ASSEZ => "trop_peu",
        pire if pire >= PSI_ALERTE => "derive",
        _ => "stable",
    };
    writeln!(sortie, "{}", json!({"bilan": {"lues": lues, "acceptees": acceptees, "alertes": alertes, "refus": refus, "psi": derive, "etat": etat, "version": modele.version}}))
}

fn main() -> io::Result<()> {
    let chemin = std::env::var("MODELE").unwrap_or_else(|_| "modele.json".into());
    match Modele::charger(&chemin) {
        Ok(modele) => servir(&modele, io::stdin().lock(), io::stdout().lock()),
        Err(erreur) => {
            eprintln!("modèle refusé : {erreur}");
            std::process::exit(2)
        }
    }
}
