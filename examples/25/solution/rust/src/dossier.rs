//! Ce que l'on veut. Tout est lu et vérifié avant le premier geste. Un seul fichier faux, et rien ne bouge.
use crate::cluster::{ETIQUETTE, Sorte};
use serde_json::{Value, json};
use std::{collections::BTreeMap, fs, path::Path};

pub const EMPREINTE: &str = "cursus/empreinte";
pub type Voulus = BTreeMap<(Sorte, String), Value>; // Toujours trié : par sorte, puis par nom.

fn nom_permis(nom: &str) -> bool {
    (1..=63).contains(&nom.len()) && !nom.starts_with('-') && !nom.ends_with('-')
        && nom.bytes().all(|o| matches!(o, b'a'..=b'z' | b'0'..=b'9' | b'-'))
}

fn lire_objet(octets: &[u8], espace: &str, application: &str) -> Option<((Sorte, String), Value)> {
    let mut o: Value = serde_json::from_slice(octets).ok()?;
    let sorte = Sorte::TOUTES.into_iter().find(|s| o["kind"] == s.nom() && o["apiVersion"] == s.version())?;
    let meta = o.get_mut("metadata")?.as_object_mut()?;
    let nom = meta.get("name")?.as_str().filter(|n| nom_permis(n))?.to_owned();
    if meta.get("namespace").is_some_and(|n| n != espace) {
        return None;
    }
    let somme = ring::digest::digest(&ring::digest::SHA256, octets);
    let empreinte: String = somme.as_ref().iter().map(|o| format!("{o:02x}")).collect();
    for (genre, cle, valeur) in [("labels", ETIQUETTE, application), ("annotations", EMPREINTE, &empreinte)] {
        meta.entry(genre).or_insert(json!({})).as_object_mut()?.insert(cle.into(), valeur.into());
    }
    Some(((sorte, nom), o))
}

pub fn lire(dossier: &Path, espace: &str, application: &str) -> Result<Voulus, String> {
    let illisible = |e: std::io::Error| format!("{} : {e}", dossier.display());
    let mut noms = vec![];
    for entree in fs::read_dir(dossier).map_err(illisible)? {
        let nom = entree.map_err(illisible)?.file_name().to_string_lossy().into_owned();
        if nom.ends_with(".json") && !nom.starts_with('.') {
            noms.push(nom);
        }
    }
    noms.sort();
    let mut voulus = Voulus::new();
    for fichier in noms {
        let octets = fs::read(dossier.join(&fichier)).map_err(illisible)?;
        let (cle, objet) = lire_objet(&octets, espace, application).ok_or_else(|| format!("{fichier} : objet refusé"))?;
        let nom = format!("{}/{}", cle.0.nom(), cle.1);
        if voulus.insert(cle, objet).is_some() {
            return Err(format!("{fichier} : {nom} est décrit deux fois"));
        }
    }
    if voulus.is_empty() {
        return Err("dossier vide : je ne supprime pas tout".into()); // Une copie ratée ressemble à « on ne veut plus rien ».
    }
    Ok(voulus)
}
