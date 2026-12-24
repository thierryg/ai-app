//! Ingestion documentaire rejouable. La sortie est une fonction de l'entrée : mêmes octets, même résultat.
//!
//! ingerer dossier <sortie> <entrée>...
//! ingerer messages <sortie>              un message JSON par ligne sur l'entrée standard
use base64::{Engine, engine::general_purpose::STANDARD as BASE64};
use serde::{Deserialize, Serialize};
use serde_json::json;
use std::cmp::Reverse;
use std::collections::{BTreeMap, HashMap, HashSet};
use std::error::Error;
use std::io::{self, BufRead, Write};
use std::path::{Path, PathBuf};
use std::{env, fs};

const CHAINE: &str = "1";            // À changer dès qu'une règle change : le lignage indique alors ce qui est à refaire.
const MOTS_MIN: usize = 20;
const SEUIL: f64 = 0.8;

struct Refus { motif: &'static str, detail: String }

fn refuser<T>(motif: &'static str, detail: impl Into<String>) -> Result<T, Refus> {
    Err(Refus { motif, detail: detail.into() })
}

fn empreinte(octets: &[u8]) -> String {
    ring::digest::digest(&ring::digest::SHA256, octets).as_ref().iter().map(|o| format!("{o:02x}")).collect()
}

// --- Des octets au texte propre ---

/// Les 32 codes que Windows-1252 ajoute à Latin-1. Cinq ne sont pas attribués.
const CP1252: [char; 32] = ['€', '\u{fffd}', '‚', 'ƒ', '„', '…', '†', '‡', 'ˆ', '‰', 'Š', '‹', 'Œ', '\u{fffd}', 'Ž', '\u{fffd}',
    '\u{fffd}', '‘', '’', '“', '”', '•', '–', '—', '˜', '™', 'š', '›', 'œ', '\u{fffd}', 'ž', 'Ÿ'];

fn depuis_1252(octets: &[u8]) -> String {
    octets.iter().map(|&o| if (0x80..0xA0).contains(&o) { CP1252[usize::from(o) - 0x80] } else { char::from(o) }).collect()
}

fn vers_1252(texte: &str) -> Option<Vec<u8>> {
    texte.chars().map(|c| match u32::from(c) {
        n @ (0..0x80 | 0xA0..=0xFF) => Some(n as u8),
        0xFFFD => None,
        _ => CP1252.iter().position(|&x| x == c).map(|i| 0x80 + i as u8),
    }).collect()                     // Un seul None, et tout le résultat vaut None.
}

/// UTF-8 d'abord : un texte Windows-1252 accentué n'y est presque jamais valide.
fn decoder(octets: &[u8]) -> (String, Vec<&'static str>) {
    let Ok(texte) = std::str::from_utf8(octets) else { return (depuis_1252(octets), vec!["windows-1252"]) };
    let texte = texte.trim_start_matches('\u{feff}');
    // « Ã© » : du UTF-8 lu une fois de trop en Windows-1252. On refait le chemin à l'envers.
    match vers_1252(texte).and_then(|o| String::from_utf8(o).ok()) {
        Some(repare) if repare != texte => (repare, vec!["double-encodage"]),
        _ => (texte.into(), vec![]),
    }
}

const ENTITES: [(&str, char); 36] = [
    ("amp", '&'), ("lt", '<'), ("gt", '>'), ("quot", '"'), ("apos", '\''), ("laquo", '«'), ("raquo", '»'), ("hellip", '…'), ("rsquo", '’'),
    ("euro", '€'), ("deg", '°'), ("agrave", 'à'), ("acirc", 'â'), ("ccedil", 'ç'), ("eacute", 'é'), ("egrave", 'è'), ("ecirc", 'ê'), ("euml", 'ë'),
    ("icirc", 'î'), ("iuml", 'ï'), ("ocirc", 'ô'), ("ugrave", 'ù'), ("ucirc", 'û'), ("uuml", 'ü'), ("oelig", 'œ'), ("Agrave", 'À'), ("Acirc", 'Â'),
    ("Ccedil", 'Ç'), ("Eacute", 'É'), ("Egrave", 'È'), ("Ecirc", 'Ê'), ("Icirc", 'Î'), ("Ocirc", 'Ô'), ("Ucirc", 'Û'), ("OElig", 'Œ'), ("nbsp", '\u{a0}')];

/// La bibliothèque standard ne connaît pas les entités HTML. Cette table suffit au français.
fn entites(texte: &str) -> String {
    let mut morceaux = texte.split('&');
    let mut rendu = morceaux.next().unwrap_or_default().to_string();
    for morceau in morceaux {
        let decode = morceau.split_once(';').and_then(|(nom, suite)| {
            let c = if let Some(nombre) = nom.strip_prefix('#') {
                let code = nombre.strip_prefix(['x', 'X']).map_or_else(|| nombre.parse().ok(), |h| u32::from_str_radix(h, 16).ok())?;
                char::from_u32(code).filter(|c| *c != '\0').unwrap_or('\u{fffd}')
            } else {
                ENTITES.iter().find(|(n, _)| *n == nom)?.1
            };
            Some((c, suite))
        });
        match decode {
            Some((c, suite)) => { rendu.push(c); rendu += suite; }
            None => { rendu.push('&'); rendu += morceau; }
        }
    }
    rendu
}

fn meta(source: &str, nom: &str) -> Option<String> {
    let (_, suite) = source.split_once(&format!("<meta name=\"{nom}\" content=\""))?;
    Some(entites(suite.split_once('"')?.0))
}

/// Une seule lecture, de gauche à droite. Assez pour des pages simples et connues : une page quelconque demande un vrai analyseur.
fn extraire_html(source: &str) -> String {
    let bas = source.to_ascii_lowercase();                       // Même longueur en octets : les positions restent valables.
    let (mut texte, mut i, mut blanc) = (String::new(), 0, false);
    while let Some(c) = source[i..].chars().next() {
        if source[i..].starts_with("<!--") && let Some(fin) = source[i..].find("-->") {
            i += fin + 3;
            continue;
        }
        if c == '<' && let Some(fin) = source[i..].find('>').filter(|&f| f > 1) {
            let ferme = bas[i + 1..].starts_with('/');
            let debut = i + 1 + usize::from(ferme);
            let nom: String = bas[debut..].chars().take_while(char::is_ascii_alphanumeric).collect();
            if !ferme && ["script", "style", "nav", "header", "footer", "aside", "form", "noscript", "template", "head"].contains(&nom.as_str())
                && let Some(suite) = bas[i..].find(&format!("</{nom}")) && let Some(bout) = bas[i + suite..].find('>') {
                i += suite + bout + 1;                           // Rien de cet élément ne nous intéresse.
                continue;
            }
            match (nom.as_str(), ferme) {
                ("h1" | "h2" | "h3" | "h4" | "h5" | "h6", false) => texte += &format!("\n\n{} ", "#".repeat(usize::from(nom.as_bytes()[1] - b'0'))),
                ("h1" | "h2" | "h3" | "h4" | "h5" | "h6", true) => texte += "\n\n",
                ("li", false) => texte += "\n- ",
                ("tr", false) => texte += "\n|",
                ("td" | "th", false) => texte.push(' '),
                ("td" | "th", true) => texte += " |",
                ("p" | "div" | "ul" | "ol" | "table" | "br" | "section" | "main" | "article" | "pre", _) => texte += "\n\n",
                _ => {}
            }
            blanc = false;
            i += fin + 1;
            continue;
        }
        if !c.is_whitespace() {
            texte.push(c);
        } else if !blanc {
            texte.push(' ');
        }
        blanc = c.is_whitespace();
        i += c.len_utf8();
    }
    entites(&texte).split('\n').map(|l| l.split(' ').filter(|m| !m.is_empty()).collect::<Vec<_>>().join(" ").trim().to_string()).collect::<Vec<_>>().join("\n")
}

/// La normalisation Unicode complète demande une bibliothèque, par exemple « unicode-normalization ». Cette table compose
/// les lettres latines courantes : assez pour le français, pas pour le vietnamien.
const COMPOSITIONS: [(char, &str, &str); 7] = [
    ('\u{300}', "AEIOUaeiou", "ÀÈÌÒÙàèìòù"), ('\u{301}', "AEIOUYaeiouy", "ÁÉÍÓÚÝáéíóúý"), ('\u{302}', "AEIOUaeiou", "ÂÊÎÔÛâêîôû"),
    ('\u{303}', "ANOano", "ÃÑÕãñõ"), ('\u{308}', "AEIOUYaeiouy", "ÄËÏÖÜŸäëïöüÿ"), ('\u{30a}', "Aa", "Åå"), ('\u{327}', "Cc", "Çç")];

fn composer(texte: &str) -> String {
    let mut rendu = String::with_capacity(texte.len());
    for c in texte.chars() {
        let lettre = COMPOSITIONS.iter().find(|(accent, ..)| *accent == c).and_then(|(_, seules, accentuees)| {
            let rang = seules.chars().position(|x| rendu.ends_with(x))?;
            accentuees.chars().nth(rang)
        });
        if lettre.is_some() {
            rendu.pop();
        }
        rendu.push(lettre.unwrap_or(c));
    }
    rendu
}

fn normaliser(texte: &str) -> String {
    let nettoye: String = composer(texte).replace("\r\n", "\n").chars().filter_map(|c| match c {
        '\r' => Some('\n'),
        '\u{200b}' | '\u{200c}' | '\u{200d}' | '\u{2060}' | '\u{feff}' | '\u{ad}' => None,
        '\u{a0}' | '\u{202f}' | '\u{2009}' => Some(' '),
        autre => Some(autre),
    }).collect();
    let mut lignes: Vec<&str> = nettoye.split('\n').map(|l| l.trim_end_matches([' ', '\t'])).collect();
    lignes.dedup_by(|a, b| a.is_empty() && b.is_empty());        // Jamais deux lignes vides de suite.
    lignes.join("\n").trim_matches('\n').to_string()
}

/// Sépare les métadonnées placées entre deux lignes « --- ».
fn entete(texte: &str) -> (&str, HashMap<String, String>) {
    let lu = texte.strip_prefix("---\n").and_then(|reste| reste.split_once("\n---\n").or_else(|| reste.strip_prefix("---\n").map(|corps| ("", corps))));
    let Some((bloc, corps)) = lu else { return (texte, HashMap::new()) };
    let metas = bloc.lines().filter_map(|l| l.split_once(':')).map(|(nom, valeur)| (nom.to_string(), valeur.trim_start().to_string())).collect();
    (corps.trim_matches('\n'), metas)
}

/// Position d'un secret. Sans bibliothèque d'expressions régulières, on écrit la recherche.
fn secret(texte: &str) -> Option<usize> {
    const MOTS: [&str; 8] = ["mot de passe", "password", "apikey", "api_key", "api key", "api-key", "jeton", "token"];
    let bas = texte.to_ascii_lowercase();
    let affecte = |i: usize| MOTS.iter().filter_map(|m| bas[i..].strip_prefix(m)).any(|suite| {
        suite.trim_start().strip_prefix([':', '=']).is_some_and(|valeur| valeur.trim_start().chars().take_while(|c| !c.is_whitespace()).count() >= 8)
    });
    let cle = |i: usize| texte[i..].strip_prefix("-----BEGIN ").and_then(|s| s.split_once("PRIVATE KEY-----"))
        .is_some_and(|(avant, _)| avant.chars().all(|c| c.is_ascii_uppercase() || c == ' '));
    texte.char_indices().map(|(i, _)| i).find(|&i| affecte(i)).or_else(|| texte.char_indices().map(|(i, _)| i).find(|&i| cle(i)))
}

fn controler(texte: &str) -> Result<usize, Refus> {
    let (perdus, mots) = (texte.matches('\u{fffd}').count(), texte.split_whitespace().count());
    if perdus > 0 {
        return refuser("illisible", format!("{perdus} caractères perdus"));
    }
    if mots < MOTS_MIN {
        return refuser("trop_court", format!("{mots} mots"));
    }
    match secret(texte) {            // Le détail donne la ligne, jamais la valeur.
        Some(ou) => refuser("secret", format!("ligne {}", texte[..ou].matches('\n').count() + 1)),
        None => Ok(mots),
    }
}

#[derive(Serialize)]
struct Document {
    source: String, empreinte: String, chaine: &'static str, corrections: Vec<&'static str>, titre: String, date: String, equipe: String, mots: usize,
    fragments: usize,
    #[serde(skip)]
    texte: String,
}

fn preparer(source: &str, octets: &[u8]) -> Result<Document, Refus> {
    if octets.trim_ascii().is_empty() {
        return refuser("vide", "0 octet utile");
    }
    let extension = Path::new(source).extension().map(|e| e.to_string_lossy().to_lowercase());
    if !matches!(extension.as_deref(), Some("md" | "txt" | "html")) {
        return refuser("format", format!("{} : extraction nécessaire", extension.map_or("sans extension".into(), |e| format!(".{e}"))));
    }
    let (brut, corrections) = decoder(octets);
    let page = extension.as_deref() == Some("html");
    let normal = normaliser(&if page { extraire_html(&brut) } else { brut.clone() });
    let (texte, mut metas) = entete(&normal);
    let mots = controler(texte)?;
    let mut valeur = |nom: &str| metas.remove(nom).or_else(|| if page { meta(&brut, nom) } else { None }).unwrap_or_default();
    Ok(Document { source: source.into(), empreinte: empreinte(octets), chaine: CHAINE, corrections, date: valeur("date"), equipe: valeur("equipe"), mots, fragments: 0,
                  titre: texte.lines().find_map(|l| l.strip_prefix("# ").filter(|t| !t.is_empty())).unwrap_or(source).into(), texte: texte.into() })
}

// --- Doublons ---

fn bardeaux(texte: &str) -> HashSet<String> {
    let bas = texte.to_lowercase();
    let mots: Vec<&str> = bas.split(|c: char| !c.is_alphanumeric()).filter(|m| !m.is_empty()).collect();
    if mots.len() < 5 { HashSet::from([mots.join(" ")]) } else { mots.windows(5).map(|f| f.join(" ")).collect() }
}

#[derive(Serialize)]
struct Ecarte { source: String, empreinte: String, motif: &'static str, detail: String }

/// Garde le plus récent de chaque groupe ; à date égale, le nom le plus court, puis l'ordre alphabétique.
fn separer_doublons(mut documents: Vec<Document>) -> (Vec<Document>, Vec<Ecarte>) {
    documents.sort_by_cached_key(|d| (Reverse(d.date.clone()), d.source.chars().count(), d.source.clone()));
    let mut gardes: Vec<(Document, HashSet<String>)> = Vec::new();
    let mut refuses = Vec::new();
    for document in documents {
        let ensemble = bardeaux(&document.texte);
        let double = gardes.iter().find_map(|(autre, reference)| {
            let communs = ensemble.intersection(reference).count();
            let ressemblance = communs as f64 / (ensemble.len() + reference.len() - communs) as f64;
            (ressemblance >= SEUIL).then(|| (if autre.texte == document.texte { "doublon" } else { "quasi_doublon" },
                                             format!("{} à {} %", autre.source, (ressemblance * 100.0) as u32)))
        });
        match double {
            Some((motif, detail)) => refuses.push(Ecarte { source: document.source, empreinte: document.empreinte, motif, detail }),
            None => gardes.push((document, ensemble)),
        }
    }
    (gardes.into_iter().map(|(d, _)| d).collect(), refuses)
}

// --- Découpage ---

enum Bloc { Titre(usize), Corps(usize, usize) }                  // Numéros de ligne, à partir de 1.

/// Niveau et texte d'un titre, si la ligne en est un.
fn titre(ligne: &str) -> Option<(usize, &str)> {
    let (dieses, texte) = ligne.split_once(' ')?;
    ((1..=6).contains(&dieses.len()) && dieses.bytes().all(|c| c == b'#')).then_some((dieses.len(), texte))
}

/// Un tableau ou un bloc de code reste entier.
fn blocs(lignes: &[&str]) -> Vec<Bloc> {
    let (mut liste, mut i) = (Vec::new(), 0);
    while i < lignes.len() {
        let debut = i;
        i += 1;
        if lignes[debut].trim().is_empty() {
            continue;
        }
        if titre(lignes[debut]).is_some() {
            liste.push(Bloc::Titre(i));
            continue;
        }
        if lignes[debut].starts_with("```") {
            while i < lignes.len() && !lignes[i].starts_with("```") { i += 1 }
            i = lignes.len().min(i + 1);
        } else {
            while i < lignes.len() && !lignes[i].trim().is_empty() && titre(lignes[i]).is_none() && !lignes[i].starts_with("```") { i += 1 }
        }
        liste.push(Bloc::Corps(debut + 1, i));
    }
    liste
}

#[derive(Serialize)]
struct Fragment {
    id: String, source: String, empreinte: String, chaine: &'static str, titre: String, debut: usize, fin: usize, mots: usize, date: String, equipe: String, texte: String,
}

/// Un fragment ne traverse jamais un titre, et regroupe des blocs entiers jusqu'à « maximum » mots.
fn decouper(d: &Document, maximum: usize) -> Vec<Fragment> {
    let lignes: Vec<&str> = d.texte.split('\n').collect();
    let mut chemin: BTreeMap<usize, &str> = BTreeMap::new();
    let mut groupes: Vec<(String, usize, usize, usize)> = Vec::new();        // Titre, début, fin, mots.
    let mut ouvert = false;
    for bloc in blocs(&lignes) {
        match bloc {
            Bloc::Titre(n) => {
                if let Some((niveau, texte)) = titre(lignes[n - 1]) {
                    chemin.split_off(&niveau);
                    chemin.insert(niveau, texte.trim());
                }
                ouvert = false;
            }
            Bloc::Corps(debut, fin) => {
                let mots: usize = lignes[debut - 1..fin].iter().map(|l| l.split_whitespace().count()).sum();
                match groupes.last_mut() {
                    Some(g) if ouvert && g.3 + mots <= maximum => { g.2 = fin; g.3 += mots; }
                    _ => groupes.push((chemin.values().copied().collect::<Vec<_>>().join(" > "), debut, fin, mots)),
                }
                ouvert = true;
            }
        }
    }
    let mut vus: HashMap<(String, String), usize> = HashMap::new();
    groupes.into_iter().map(|(titre, debut, fin, mots)| {
        let texte = lignes[debut - 1..fin].join("\n");
        let rang = vus.entry((titre.clone(), texte.clone())).or_insert(0);
        *rang += 1;
        // Sans numéro de ligne : corriger une section ne change pas l'identité des autres.
        let id = empreinte(format!("{}\n{titre}\n{rang}\n{texte}", d.source).as_bytes())[..16].to_string();
        Fragment { id, source: d.source.clone(), empreinte: d.empreinte.clone(), chaine: CHAINE, titre, debut, fin, mots, date: d.date.clone(), equipe: d.equipe.clone(), texte }
    }).collect()
}

// --- Sorties ---

/// Un lecteur voit l'ancien fichier ou le nouveau, jamais une moitié.
fn ecrire(chemin: PathBuf, contenu: &str) -> io::Result<()> {
    let provisoire = PathBuf::from(format!("{}.tmp", chemin.display()));
    fs::write(&provisoire, contenu)?;
    fs::rename(provisoire, chemin)
}

fn ecrire_lignes<T: Serialize>(chemin: PathBuf, elements: &[T]) -> io::Result<()> {
    ecrire(chemin, &elements.iter().map(|e| json!(e).to_string() + "\n").collect::<String>())
}

/// Recalcule toute la sortie à partir de {source: octets}. Rend les sources refusées, et deux totaux.
fn ingerer(entrees: &BTreeMap<String, Vec<u8>>, sortie: &Path) -> io::Result<(HashSet<String>, usize, usize)> {
    let maximum = env::var("MOTS_MAX").ok().and_then(|m| m.parse().ok()).unwrap_or(120);
    let (mut documents, mut quarantaine) = (Vec::new(), Vec::new());
    for (source, octets) in entrees {
        match preparer(source, octets) {
            Ok(document) => documents.push(document),
            Err(Refus { motif, detail }) => quarantaine.push(Ecarte { source: source.clone(), empreinte: empreinte(octets), motif, detail }),
        }
    }
    let (mut gardes, refuses) = separer_doublons(documents);
    quarantaine.extend(refuses);
    gardes.sort_by(|a, b| a.source.cmp(&b.source));
    quarantaine.sort_by(|a, b| a.source.cmp(&b.source));

    let textes = sortie.join("textes");
    fs::create_dir_all(&textes)?;
    let mut fragments = Vec::new();
    for document in &mut gardes {
        let nouveaux = decouper(document, maximum);
        document.fragments = nouveaux.len();
        fragments.extend(nouveaux);
        ecrire(textes.join(&document.source), &document.texte)?;
    }
    for fichier in fs::read_dir(&textes)? {
        let fichier = fichier?;
        if !gardes.iter().any(|d| d.source.as_str() == fichier.file_name()) {
            fs::remove_file(fichier.path())?;
        }
    }
    ecrire_lignes(sortie.join("documents.jsonl"), &gardes)?;
    ecrire_lignes(sortie.join("quarantaine.jsonl"), &quarantaine)?;
    ecrire_lignes(sortie.join("fragments.jsonl"), &fragments)?;
    Ok((quarantaine.into_iter().map(|q| q.source).collect(), gardes.len(), fragments.len()))
}

// --- Au fil de l'eau ---

#[derive(Deserialize, Serialize, PartialEq, Clone, Copy)]
#[serde(rename_all = "lowercase")]
enum Action { Depot, Suppression }

#[derive(Deserialize)]
struct Message { id: String, source: String, version: i64, action: Action, #[serde(default)] contenu: Option<String> }

#[derive(Deserialize, Serialize)]
struct Depose { version: i64, action: Action, contenu: String }

fn valider(ligne: &str) -> Option<(String, String, Depose)> {
    let m: Message = serde_json::from_str(ligne).ok()?;
    let sur = m.source.starts_with(|c: char| c.is_ascii_alphanumeric()) && m.source.chars().all(|c| c.is_ascii_alphanumeric() || "._-".contains(c));
    let contenu = if m.action == Action::Depot { m.contenu? } else { String::new() };
    (sur && BASE64.decode(&contenu).is_ok()).then_some((m.id, m.source, Depose { version: m.version, action: m.action, contenu }))
}

/// Chaque message met à jour le dépôt, puis tout est recalculé. Rejouer un message ne change rien.
fn suivre(sortie: &Path) -> Result<(), Box<dyn Error>> {
    fs::create_dir_all(sortie)?;
    let chemin = sortie.join("depot.json");
    let mut depot: BTreeMap<String, Depose> = if chemin.exists() { serde_json::from_slice(&fs::read(&chemin)?)? } else { BTreeMap::new() };
    let recalculer = |depot: &BTreeMap<String, Depose>| -> Result<HashSet<String>, Box<dyn Error>> {
        let entrees = depot.iter().filter(|(_, d)| d.action == Action::Depot).map(|(s, d)| Ok((s.clone(), BASE64.decode(&d.contenu)?))).collect::<Result<_, base64::DecodeError>>()?;
        Ok(ingerer(&entrees, sortie)?.0)
    };
    recalculer(&depot)?;             // Répare une sortie laissée incomplète par un arrêt brutal.
    for ligne in io::stdin().lock().split(b'\n') {
        let Some((id, source, depose)) = std::str::from_utf8(&ligne?).ok().and_then(valider) else {
            println!("{}", json!({"id": null, "resultat": "invalide"}));
            continue;
        };
        let resultat = match depot.get(&source) {
            Some(connu) if depose.version == connu.version => "deja_vu",
            Some(connu) if depose.version < connu.version => "ancien",
            _ => {
                let action = depose.action;
                // Une suppression laisse une trace : sans elle, un vieux dépôt en retard ferait revivre le document.
                depot.insert(source.clone(), depose);
                ecrire(chemin.clone(), &serde_json::to_string(&depot)?)?;
                let refuses = recalculer(&depot)?;
                if action == Action::Suppression { "supprime" } else if refuses.contains(&source) { "quarantaine" } else { "ingere" }
            }
        };
        println!("{}", json!({"id": id, "resultat": resultat}));
        io::stdout().flush()?;
    }
    Ok(())
}

fn main() -> Result<(), Box<dyn Error>> {
    let arguments: Vec<String> = env::args().skip(1).collect();
    match arguments.iter().map(String::as_str).collect::<Vec<_>>().as_slice() {
        ["dossier", sortie, dossiers @ ..] if !dossiers.is_empty() => {
            let mut chemins = Vec::new();
            for dossier in dossiers {
                for fichier in fs::read_dir(dossier)? {
                    chemins.push(fichier?.path());
                }
            }
            chemins.sort();
            let entrees = chemins.iter().filter(|c| c.is_file())
                .map(|c| Ok((c.file_name().unwrap_or_default().to_string_lossy().into_owned(), fs::read(c)?))).collect::<io::Result<_>>()?;
            let (refuses, documents, fragments) = ingerer(&entrees, Path::new(sortie))?;
            println!("{}", json!({"documents": documents, "fragments": fragments, "quarantaine": refuses.len()}));
            Ok(())
        }
        ["messages", sortie] => suivre(Path::new(sortie)),
        _ => Err("Usage : ingerer dossier <sortie> <entrée>... | ingerer messages <sortie>".into()),
    }
}
