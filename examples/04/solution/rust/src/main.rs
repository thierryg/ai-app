//! Tokeniseur BPE, tête d'attention et échantillonneur, sans bibliothèque de calcul.
use serde::Deserialize;
use serde_json::{Value, json};
use std::collections::HashMap;

type Paire = (usize, usize);
type Matrice = Vec<Vec<f64>>;

#[derive(Deserialize)]
#[serde(tag = "commande", rename_all = "lowercase")]
enum Demande {
    Entrainer { texte: String, nombre: usize },
    Encoder { texte: String, fusions: Vec<Paire> },
    Decoder { jetons: Vec<usize>, fusions: Vec<Paire> },
    Attention { q: Matrice, k: Matrice, v: Matrice, masque: bool },
    Distribution { scores: Vec<f64>, temperature: f64, top_k: usize, top_p: f64 },
    Tirer { probabilites: Vec<f64>, hasard: f64 },
}

fn octets(texte: &str) -> Vec<usize> {
    texte.bytes().map(usize::from).collect()
}

fn fusionner(ids: &[usize], paire: Paire, nouveau: usize) -> Vec<usize> {
    let (mut sortie, mut i) = (Vec::with_capacity(ids.len()), 0);
    while i < ids.len() {
        if i + 1 < ids.len() && (ids[i], ids[i + 1]) == paire {
            sortie.push(nouveau);
            i += 2;
        } else {
            sortie.push(ids[i]);
            i += 1;
        }
    }
    sortie
}

fn entrainer(texte: &str, nombre: usize) -> Vec<Paire> {
    let (mut ids, mut fusions) = (octets(texte), Vec::new());
    for nouveau in 256..256 + nombre {
        let mut paires: HashMap<Paire, usize> = HashMap::new();
        for p in ids.windows(2) {
            *paires.entry((p[0], p[1])).or_default() += 1;
        }
        // La plus fréquente, puis la plus petite : l'ordre d'une HashMap change à chaque exécution.
        match paires.into_iter().min_by_key(|&(p, n)| (std::cmp::Reverse(n), p)) {
            Some((paire, vues)) if vues >= 2 => {
                ids = fusionner(&ids, paire, nouveau);
                fusions.push(paire);
            }
            _ => break,
        }
    }
    fusions
}

fn encoder(texte: &str, fusions: &[Paire]) -> Vec<usize> {
    fusions.iter().enumerate().fold(octets(texte), |ids, (rang, &p)| fusionner(&ids, p, 256 + rang))
}

fn decoder(jetons: &[usize], fusions: &[Paire]) -> Result<Vec<usize>, String> {
    let mut table: Vec<Vec<usize>> = (0..256).map(|o| vec![o]).collect();
    for &(a, b) in fusions {
        let (a, b) = (table.get(a).ok_or("fusion inconnue")?, table.get(b).ok_or("fusion inconnue")?);
        table.push([a.as_slice(), b.as_slice()].concat());
    }
    let morceaux: Option<Vec<_>> = jetons.iter().map(|&j| table.get(j).cloned()).collect();
    Ok(morceaux.ok_or("jeton inconnu")?.concat())
}

fn softmax(scores: &[f64]) -> Vec<f64> {
    let haut = scores.iter().copied().fold(f64::NEG_INFINITY, f64::max);
    let exposants: Vec<f64> = scores.iter().map(|s| (s - haut).exp()).collect();
    let somme: f64 = exposants.iter().sum();
    exposants.iter().map(|e| e / somme).collect()
}

fn attention(q: &Matrice, k: &Matrice, v: &Matrice, masque: bool) -> Result<(Matrice, Matrice), String> {
    let (n, d) = (k.len(), k.first().map_or(0, Vec::len));
    let largeur = v.first().map_or(0, Vec::len);
    if d == 0 || v.len() != n || q.iter().chain(k).any(|l| l.len() != d) || v.iter().any(|l| l.len() != largeur) {
        return Err("dimensions incompatibles".into());
    }
    let poids: Matrice = q.iter().enumerate().map(|(i, requete)| {
        let scores: Vec<f64> = k.iter().enumerate().map(|(j, cle)| {
            if masque && j > i { return f64::NEG_INFINITY; }
            requete.iter().zip(cle).map(|(a, b)| a * b).sum::<f64>() / (d as f64).sqrt()
        }).collect();
        softmax(&scores)
    }).collect();
    let sortie = poids.iter()
        .map(|rang| (0..largeur).map(|c| rang.iter().zip(v).map(|(p, l)| p * l[c]).sum()).collect())
        .collect();
    Ok((poids, sortie))
}

fn distribution(scores: &[f64], temperature: f64, top_k: usize, top_p: f64) -> Vec<f64> {
    let mut ordre: Vec<usize> = (0..scores.len()).collect();
    ordre.sort_by(|&a, &b| scores[b].total_cmp(&scores[a]).then(a.cmp(&b)));
    let mut diviseur = temperature;
    if temperature == 0.0 {
        ordre.truncate(1);
        diviseur = 1.0;
    }
    if top_k > 0 {
        ordre.truncate(top_k);
    }
    let p = softmax(&ordre.iter().map(|&i| scores[i] / diviseur).collect::<Vec<_>>());
    let (mut garde, mut total) = (0, 0.0);
    while garde < p.len() && total < top_p {
        total += p[garde];
        garde += 1;
    }
    let mut resultat = vec![0.0; scores.len()];
    for (&i, x) in ordre[..garde].iter().zip(&p) {
        resultat[i] = x / total;
    }
    resultat
}

fn tirer(probabilites: &[f64], hasard: f64) -> Option<usize> {
    let mut total = 0.0;
    for (i, p) in probabilites.iter().enumerate() {
        total += p;
        if hasard < total {
            return Some(i);
        }
    }
    probabilites.iter().rposition(|&p| p > 0.0)
}

fn traiter(demande: Demande) -> Result<Value, String> {
    Ok(match demande {
        Demande::Entrainer { texte, nombre } => json!({"fusions": entrainer(&texte, nombre)}),
        Demande::Encoder { texte, fusions } => json!({"jetons": encoder(&texte, &fusions)}),
        Demande::Decoder { jetons, fusions } => json!({"octets": decoder(&jetons, &fusions)?}),
        Demande::Attention { q, k, v, masque } => {
            let (poids, sortie) = attention(&q, &k, &v, masque)?;
            json!({"poids": poids, "sortie": sortie})
        }
        Demande::Distribution { scores, temperature, top_k, top_p } => {
            json!({"probabilites": distribution(&scores, temperature, top_k, top_p)})
        }
        Demande::Tirer { probabilites, hasard } => {
            json!({"jeton": tirer(&probabilites, hasard).ok_or("aucune probabilité positive")?})
        }
    })
}

fn main() {
    let resultat = serde_json::from_reader(std::io::stdin()).map_err(|e| e.to_string()).and_then(traiter);
    match resultat {
        Ok(reponse) => println!("{reponse}"),
        Err(erreur) => {
            eprintln!("entrée invalide : {erreur}");
            std::process::exit(1);
        }
    }
}
