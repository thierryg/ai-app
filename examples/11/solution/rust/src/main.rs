//! Moteur de recherche hybride : exacte par le sens, BM25 par les mots, fusion RRF, et Qdrant pour passer à l'échelle.
use serde_json::{Map, Value, json};
use std::collections::{HashMap, HashSet};
use std::io::{BufRead, Write};
use std::{env, error, fs, io, path::Path, process, time::Duration};

const K1: f64 = 1.2;
const B: f64 = 0.75;
const RRF: f64 = 60.0;
const PROFONDEUR: usize = 20;

/// Les erreurs annoncées au client. Le compilateur vérifie qu'aucun nom n'est mal écrit.
#[derive(Clone, Copy, Debug)]
enum Erreur { Json, Mode, K, Question, Vecteur, Qdrant }

impl Erreur {
    fn nom(self) -> &'static str {
        match self {
            Self::Json => "json", Self::Mode => "mode", Self::K => "k",
            Self::Question => "question", Self::Vecteur => "vecteur", Self::Qdrant => "qdrant",
        }
    }
}

type Reponse<T> = Result<T, Erreur>;

/// La bibliothèque standard ne décompose pas les accents : une table suffit au français.
fn sans_accent(c: char) -> &'static str {
    match c {
        'à'..='å' => "a", 'ç' => "c", 'è'..='ë' => "e", 'ì'..='ï' => "i", 'ñ' => "n",
        'ò'..='ö' => "o", 'ù'..='ü' => "u", 'ý' | 'ÿ' => "y", 'œ' => "oe", 'æ' => "ae",
        _ => " ",
    }
}

/// Minuscules, sans accents, suites de lettres et de chiffres. La même fonction pour le corpus et la question.
fn mots(texte: &str) -> Vec<String> {
    let mut plat = String::with_capacity(texte.len());
    for c in texte.to_lowercase().chars().filter(|c| !('\u{300}'..='\u{36f}').contains(c)) {
        if c.is_ascii_alphanumeric() { plat.push(c) } else { plat.push_str(sans_accent(c)) }
    }
    plat.split_whitespace().map(String::from).collect()
}

fn normaliser(v: &[f64]) -> Reponse<Vec<f64>> {
    let longueur = v.iter().map(|x| x * x).sum::<f64>().sqrt();
    if longueur == 0.0 || !longueur.is_finite() { return Err(Erreur::Vecteur) }
    Ok(v.iter().map(|x| x / longueur).collect())
}

struct Moteur {
    fragments: Vec<Value>,
    vecteurs: Vec<Vec<f64>>,
    dimension: usize,
    normes: Vec<f64>,
    index: HashMap<String, HashMap<usize, f64>>, // mot : fragment : occurrences
}

impl Moteur {
    fn charger(dossier: &Path) -> Result<Self, Box<dyn error::Error>> {
        let fragments = fs::read_to_string(dossier.join("corpus.jsonl"))?.lines()
            .map(serde_json::from_str).collect::<Result<Vec<Value>, _>>()?;
        let octets = fs::read(dossier.join("corpus.f32"))?;
        let dimension = octets.len() / 4 / fragments.len();
        let nombres: Vec<f64> = octets.chunks_exact(4).map(|o| f32::from_le_bytes([o[0], o[1], o[2], o[3]]).into()).collect();
        let vecteurs = nombres.chunks_exact(dimension).map(normaliser).collect::<Reponse<_>>().map_err(|_| "vecteur nul")?;

        let mut index: HashMap<String, HashMap<usize, f64>> = HashMap::new();
        let mut tailles = Vec::new();
        for (i, f) in fragments.iter().enumerate() {
            let liste = mots(&format!("{}\n{}", f["titre"].as_str().unwrap_or(""), f["texte"].as_str().unwrap_or("")));
            tailles.push(liste.len() as f64);
            for mot in liste { *index.entry(mot).or_default().entry(i).or_default() += 1.0; }
        }
        let moyenne = tailles.iter().sum::<f64>() / tailles.len() as f64;
        let normes = tailles.iter().map(|t| K1 * (1.0 - B + B * t / moyenne)).collect();
        Ok(Self { fragments, vecteurs, dimension, normes, index })
    }

    fn id(&self, i: usize) -> &str { self.fragments[i]["id"].as_str().unwrap_or("") }

    /// À score égal, l'identifiant décide : l'ordre ne dépend pas du hasard.
    fn classer(&self, notes: HashMap<usize, f64>, k: usize) -> Vec<(usize, f64)> {
        let mut ordre: Vec<_> = notes.into_iter().collect();
        ordre.sort_by(|a, b| b.1.total_cmp(&a.1).then_with(|| self.id(a.0).cmp(self.id(b.0))));
        ordre.truncate(k);
        ordre
    }

    fn permis(&self, filtre: Option<&Map<String, Value>>) -> Vec<bool> {
        self.fragments.iter().map(|f| filtre.is_none_or(|c| c.iter().all(|(champ, valeur)| f.get(champ) == Some(valeur)))).collect()
    }

    fn valider(&self, vecteur: &Value) -> Reponse<Vec<f64>> {
        let nombres: Option<Vec<f64>> = vecteur.as_array().ok_or(Erreur::Vecteur)?.iter().map(Value::as_f64).collect();
        match nombres {
            Some(v) if v.len() == self.dimension => normaliser(&v),
            _ => Err(Erreur::Vecteur),
        }
    }

    fn exacte(&self, vecteur: &Value, permis: &[bool]) -> Reponse<HashMap<usize, f64>> {
        let q = self.valider(vecteur)?;
        Ok(self.vecteurs.iter().enumerate().filter(|(i, _)| permis[*i])
            .map(|(i, v)| (i, q.iter().zip(v).map(|(a, b)| a * b).sum())).collect())
    }

    fn bm25(&self, question: &str, permis: &[bool]) -> HashMap<usize, f64> {
        let (mut notes, mut vus, vide) = (HashMap::new(), HashSet::new(), HashMap::new());
        for mot in mots(question) {
            let presents = self.index.get(&mot).unwrap_or(&vide);
            if !vus.insert(mot) { continue }
            let (n, p) = (self.fragments.len() as f64, presents.len() as f64);
            let rarete = (1.0 + (n - p + 0.5) / (p + 0.5)).ln();
            for (&i, f) in presents.iter().filter(|(i, _)| permis[**i]) {
                *notes.entry(i).or_default() += rarete * f * (K1 + 1.0) / (f + self.normes[i]);
            }
        }
        notes
    }

    fn hybride(&self, question: &str, vecteur: &Value, permis: &[bool]) -> Reponse<HashMap<usize, f64>> {
        let mut notes = HashMap::new();
        for liste in [self.exacte(vecteur, permis)?, self.bm25(question, permis)] {
            for (rang, (i, _)) in self.classer(liste, PROFONDEUR).into_iter().enumerate() {
                *notes.entry(i).or_default() += 1.0 / (RRF + rang as f64 + 1.0);
            }
        }
        Ok(notes)
    }

    // --- Qdrant, par son API HTTP ---

    fn indexer(&self) -> Reponse<usize> {
        let base = collection();
        qdrant("PUT", &base, &json!({"vectors": {"size": self.dimension, "distance": "Cosine"}}))?;
        // L'index du filtre avant les points : le graphe en tient alors compte.
        qdrant("PUT", &format!("{base}/index?wait=true"), &json!({"field_name": "equipe", "field_schema": "keyword"}))?;
        let points: Vec<Value> = (0..self.fragments.len())
            .map(|i| json!({"id": numero(self.id(i)), "vector": self.vecteurs[i], "payload": self.fragments[i]})).collect();
        for lot in points.chunks(64) {
            qdrant("PUT", &format!("{base}/points?wait=true"), &json!({"points": lot}))?;
        }
        Ok(points.len())
    }

    fn chercher_qdrant(&self, requete: &Value, k: usize) -> Reponse<Vec<Value>> {
        let mut corps = json!({"query": self.valider(&requete["vecteur"])?, "limit": k, "with_payload": ["id"]});
        if let Some(filtre) = requete["filtre"].as_object().filter(|f| !f.is_empty()) {
            let conditions: Vec<Value> = filtre.iter().map(|(c, v)| json!({"key": c, "match": {"value": v}})).collect();
            corps["filter"] = json!({"must": conditions});
        }
        if let Some(ef) = requete.get("ef") { corps["params"] = json!({"hnsw_ef": ef}); }
        let recu = qdrant("POST", &format!("{}/points/query", collection()), &corps)?;
        let points = recu["points"].as_array().ok_or(Erreur::Qdrant)?;
        Ok(points.iter().map(|p| json!({"id": p["payload"]["id"], "score": p["score"]})).collect())
    }

    // --- Une requête par ligne ---

    fn repondre(&self, ligne: &str) -> Reponse<Vec<Value>> {
        let requete: Value = serde_json::from_str(ligne).ok().filter(Value::is_object).ok_or(Erreur::Json)?;
        let mode = requete["mode"].as_str().filter(|m| ["exacte", "bm25", "hybride", "qdrant"].contains(m)).ok_or(Erreur::Mode)?;
        let k = match requete.get("k") {
            None => 5,
            Some(v) => v.as_u64().filter(|k| (1..=100).contains(k)).ok_or(Erreur::K)? as usize,
        };
        let question = requete["question"].as_str();
        if matches!(mode, "bm25" | "hybride") && question.is_none() { return Err(Erreur::Question) }
        if mode == "qdrant" { return self.chercher_qdrant(&requete, k) }
        let (permis, question) = (self.permis(requete["filtre"].as_object()), question.unwrap_or(""));
        let notes = match mode {
            "exacte" => self.exacte(&requete["vecteur"], &permis)?,
            "bm25" => self.bm25(question, &permis),
            _ => self.hybride(question, &requete["vecteur"], &permis)?,
        };
        Ok(self.classer(notes, k).into_iter().map(|(i, score)| json!({"id": self.id(i), "score": score})).collect())
    }
}

fn collection() -> String {
    format!("/collections/{}", env::var("COLLECTION").unwrap_or_else(|_| "fragments".into()))
}

fn qdrant(methode: &str, chemin: &str, corps: &Value) -> Reponse<Value> {
    let adresse = env::var("QDRANT_URL").unwrap_or_default() + chemin;
    let requete = if methode == "PUT" { ureq::put(adresse) } else { ureq::post(adresse) };
    let envoi = requete.header("api-key", env::var("QDRANT_API_KEY").unwrap_or_default())
        .config().timeout_global(Some(Duration::from_secs(30))).build().send_json(corps);
    match envoi {
        Ok(mut reponse) => {
            let mut recu: Value = reponse.body_mut().read_json().map_err(|_| Erreur::Qdrant)?;
            Ok(recu["result"].take())
        }
        Err(ureq::Error::StatusCode(409)) if methode == "PUT" => Ok(Value::Null), // La collection existe déjà.
        Err(_) => Err(Erreur::Qdrant),
    }
}

/// Qdrant veut un UUID. On le tire de l'identifiant par un hachage FNV-1a : réindexer remplace, sans jamais ajouter.
fn numero(identifiant: &str) -> String {
    let hacher = |depart: u64| identifiant.bytes().fold(depart, |h, o| (h ^ u64::from(o)).wrapping_mul(0x0100_0000_01b3));
    let h = format!("{:016x}{:016x}", hacher(0xcbf2_9ce4_8422_2325), hacher(0x6c62_272e_07bb_0142));
    format!("{}-{}-{}-{}-{}", &h[..8], &h[8..12], &h[12..16], &h[16..20], &h[20..])
}

fn principal() -> Result<(), Box<dyn error::Error>> {
    let arguments: Vec<String> = env::args().skip(1).collect();
    let (dossier, indexer) = match arguments.as_slice() {
        [d] => (d, false),
        [d, c] if c == "indexer" => (d, true),
        _ => return Err("usage : recherche DOSSIER [indexer]".into()),
    };
    let moteur = Moteur::charger(Path::new(dossier))?;
    if indexer {
        println!("{}", json!({"indexes": moteur.indexer().map_err(Erreur::nom)?}));
        return Ok(());
    }
    let mut sortie = io::stdout().lock();
    for ligne in io::stdin().lock().lines() {
        let reponse = match moteur.repondre(&ligne?) {
            Ok(resultats) => json!({"resultats": resultats}),
            Err(erreur) => json!({"erreur": erreur.nom()}),
        };
        writeln!(sortie, "{reponse}")?;
        sortie.flush()?;
    }
    Ok(())
}

fn main() {
    if let Err(erreur) = principal() {
        eprintln!("Erreur : {erreur}");
        process::exit(1);
    }
}
