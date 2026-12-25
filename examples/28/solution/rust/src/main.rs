//! Le relais d'un assistant documentaire : des versions scellées, un canari, des gardes, un journal que l'on peut rejouer.
//! Une ligne JSON entre, une ligne JSON sort : question, retour, rejouer, canari, promouvoir, revenir, etat.
use serde::{Deserialize, Serialize};
use serde_json::{Value, json};
use std::collections::{BTreeMap, HashMap, HashSet};
use std::error::Error;
use std::io::{BufRead, Write};
use std::path::{Path, PathBuf};
use std::time::Duration;
use std::{env, fs, io};

const PIECES: [&str; 6] = ["prompt", "modele", "parametres", "index", "gardes", "jeu"];

#[derive(Deserialize)]
struct Scellee {
    id: String,
    pieces: HashMap<String, String>,
}

#[derive(Deserialize)]
struct Parametres {
    temperature: f64,
    max_tokens: u32,
    passages: usize,
}

#[derive(Deserialize)]
struct Gardes {
    longueur_max: usize,
    entree: Vec<String>,
    sortie: Vec<String>,
    source: bool,
    repli: String,
}

#[derive(Deserialize)]
struct Passage {
    id: String,
    texte: String,
    #[serde(skip)]
    mots: HashSet<String>,
}

struct Version {
    id: String,
    prompt: String,
    modele: String,
    parametres: Parametres,
    gardes: Gardes,
    index: Vec<Passage>,
}

#[derive(Clone, Serialize, Deserialize)]
struct Etat {
    stable: String,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    precedente: Option<String>,
    canari: Option<String>,
    part: u32,
}

#[derive(Clone, Default, Serialize, Deserialize)]
struct Trace {
    trace: String,
    version: String,
    personne: String,
    question: String,
    passages: Vec<String>,
    demande: Option<String>,
    brut: Option<String>,
    modele: Option<String>,
    jetons: u64,
    garde: Option<String>,
    #[serde(skip)]
    notee: bool,
}

#[derive(Default, Serialize)]
struct Compteur {
    demandes: u64,
    gardes: u64,
    mauvais: u64,
    pannes: u64,
    modele_inattendu: u64,
    jetons: u64,
}

/// Un ordre refusé se dit à l'appelant. Tout le reste arrête le programme.
enum Echec {
    Refus(String),
    Grave(io::Error),
}
impl From<io::Error> for Echec {
    fn from(e: io::Error) -> Self {
        Echec::Grave(e)
    }
}
type Rendu = Result<Value, Echec>;

fn refus<T>(motif: impl Into<String>) -> Result<T, Echec> {
    Err(Echec::Refus(motif.into()))
}

fn empreinte(texte: &str) -> String {
    ring::digest::digest(&ring::digest::SHA256, texte.as_bytes()).as_ref().iter().map(|o| format!("{o:02x}")).collect()
}

/// Une version est la somme de ses pièces : changer un octet de l'une change le nom de l'ensemble.
fn identifiant(pieces: &HashMap<String, String>) -> Option<String> {
    let tout = PIECES.iter().map(|p| Some(format!("{p}\n{}\n", empreinte(pieces.get(*p)?)))).collect::<Option<String>>()?;
    Some(empreinte(&tout)[..12].to_string())
}

fn fnv(texte: &str) -> u32 {
    texte.bytes().fold(2166136261, |h, o| (h ^ u32::from(o)).wrapping_mul(16777619))
}

/// Lettres et chiffres ASCII, ou caractères non ASCII, sur au moins quatre octets.
fn mots(texte: &str) -> HashSet<String> {
    texte.to_ascii_lowercase().split(|c: char| c.is_ascii() && !c.is_ascii_alphanumeric()).filter(|m| m.len() >= 4).map(str::to_string).collect()
}

fn ouvrir(chemin: &Path) -> Result<Version, Box<dyn Error>> {
    let s: Scellee = serde_json::from_slice(&fs::read(chemin)?)?;
    let nom = chemin.file_stem().unwrap_or_default().to_string_lossy();
    if s.id != nom || identifiant(&s.pieces).as_ref() != Some(&s.id) {
        return Err(format!("{nom} : la version a été modifiée après avoir été scellée").into());
    }
    let mut index = s.pieces["index"].lines().filter(|l| !l.trim().is_empty()).map(serde_json::from_str).collect::<Result<Vec<Passage>, _>>()?;
    index.iter_mut().for_each(|p| p.mots = mots(&p.texte));
    Ok(Version { index, prompt: s.pieces["prompt"].clone(), modele: s.pieces["modele"].clone(), parametres: serde_json::from_str(&s.pieces["parametres"])?, gardes: serde_json::from_str(&s.pieces["gardes"])?, id: s.id })
}

/// Tout ce qui part vers le modèle, reconstruit à l'identique depuis la version et la question.
fn preparer(v: &Version, question: &str) -> (Vec<String>, String) {
    let q = mots(question);
    let mut notes: Vec<_> = v.index.iter().map(|p| (q.intersection(&p.mots).count(), p)).filter(|(n, _)| *n > 0).collect();
    notes.sort_by_key(|(n, _)| std::cmp::Reverse(*n)); // Tri stable : à égalité, l'ordre de l'index.
    notes.truncate(v.parametres.passages);
    let texte: String = notes.iter().map(|(_, p)| format!("[{}] {}\n", p.id, p.texte)).collect();
    (notes.iter().map(|(_, p)| p.id.clone()).collect(), format!("Passages :\n{texte}\nQuestion : {question}"))
}

fn contient(texte: &str, interdits: &[String]) -> bool {
    let texte = texte.to_ascii_lowercase();
    interdits.iter().any(|x| texte.contains(x.as_str()))
}

struct Relais {
    versions: HashMap<String, Version>,
    chemin: PathBuf,
    journal: PathBuf,
    url: String,
    minimum: u32,
    marge: f64,
    etat: Etat,
    traces: HashMap<String, Trace>,
    compteurs: BTreeMap<String, Compteur>,
    essai: HashMap<String, (u32, u32)>,
    http: ureq::Agent,
}

impl Relais {
    fn demarrer() -> Result<Self, Box<dyn Error>> {
        let mut versions = HashMap::new();
        for f in fs::read_dir(env::var("VERSIONS")?)? {
            let f = f?.path();
            if f.extension().is_some_and(|x| x == "json") {
                let v = ouvrir(&f)?;
                versions.insert(v.id.clone(), v);
            }
        }
        let (chemin, journal) = (PathBuf::from(env::var("ETAT")?), PathBuf::from(env::var("JOURNAL")?));
        let etat: Etat = serde_json::from_slice(&fs::read(&chemin)?)?;
        if let Some(v) = [Some(&etat.stable), etat.canari.as_ref()].into_iter().flatten().find(|v| !versions.contains_key(*v)) {
            return Err(format!("version {v} introuvable").into());
        }
        let ancien = if journal.exists() { fs::read_to_string(&journal)? } else { String::new() };
        let traces = ancien.lines().map(|l| serde_json::from_str::<Trace>(l).map(|t| (t.trace.clone(), t))).collect::<Result<_, _>>()?;
        let minimum = env::var("MINIMUM").unwrap_or("20".into()).parse()?;
        let marge = env::var("MARGE").unwrap_or("0.1".into()).parse()?;
        let http = ureq::Agent::config_builder().timeout_global(Some(Duration::from_secs(60))).build().into();
        let url = env::var("LLM_BASE_URL")?.trim_end_matches('/').to_string();
        Ok(Relais { versions, chemin, journal, url, minimum, marge, etat, traces, compteurs: BTreeMap::new(), essai: HashMap::new(), http })
    }

    // --- Les versions en service ---

    fn enregistrer(&mut self, etat: Etat) -> Rendu {
        let r = json!(etat);
        self.etat = etat;
        self.essai.clear(); // Une nouvelle comparaison commence.
        let provisoire = self.chemin.with_extension("tmp");
        fs::write(&provisoire, format!("{r}\n"))?;
        fs::rename(provisoire, &self.chemin)?;
        Ok(r)
    }

    /// La même personne reste du même côté. Augmenter la part ne fait qu'ajouter des personnes.
    fn choisir(&self, utilisateur: &str) -> &Version {
        match &self.etat.canari {
            Some(c) if fnv(utilisateur) % 100 < self.etat.part => &self.versions[c],
            _ => &self.versions[&self.etat.stable],
        }
    }

    fn mesurer(&mut self, version: &str, demande: u32, echec: bool) {
        let m = self.essai.entry(version.into()).or_default();
        m.0 += demande;
        m.1 += u32::from(echec);
    }

    /// Le canari échoue-t-il nettement plus que la version stable, pendant la même période ?
    fn signaler(&mut self, mut r: Value) -> Rendu {
        let Some(canari) = self.etat.canari.clone() else { return Ok(r) };
        let stable = self.etat.stable.clone();
        let lire = |v: &str| self.essai.get(v).copied().unwrap_or_default();
        let ((n, rates), (n0, rates0)) = (lire(&canari), lire(&stable));
        if n < self.minimum || n0 == 0 || f64::from(rates) / f64::from(n) <= f64::from(rates0) / f64::from(n0) + self.marge {
            return Ok(r);
        }
        self.enregistrer(Etat { canari: None, part: 0, ..self.etat.clone() })?;
        r["evenement"] = format!("retour arrière : {canari} échoue {rates} fois sur {n}, {stable} {rates0} fois sur {n0}").into();
        Ok(r)
    }

    // --- Une question ---

    fn appeler(&self, v: &Version, utilisateur: &str) -> Option<(String, String, u64)> {
        let corps = json!({"model": v.modele, "temperature": v.parametres.temperature, "max_tokens": v.parametres.max_tokens,
            "messages": [{"role": "system", "content": v.prompt}, {"role": "user", "content": utilisateur}]});
        let d: Value = self.http.post(format!("{}/chat/completions", self.url)).send_json(&corps).ok()?.body_mut().read_json().ok()?;
        let usage = |c: &str| d["usage"][c].as_u64();
        Some((d["choices"][0]["message"]["content"].as_str()?.into(), d["model"].as_str()?.into(), usage("prompt_tokens")? + usage("completion_tokens")?))
    }

    fn repondre(&mut self, question: &str, utilisateur: &str) -> Rendu {
        let v = self.choisir(utilisateur);
        let g = &v.gardes;
        let mut e = Trace { trace: format!("t{}", self.traces.len() + 1), version: v.id.clone(), personne: format!("{:08x}", fnv(utilisateur)), question: question.into(), ..Trace::default() };
        let mut garde = None;
        if question.chars().count() > g.longueur_max {
            garde = Some("entree : trop longue");
            e.question = question.chars().take(g.longueur_max).collect();
        } else if contient(question, &g.entree) {
            garde = Some("entree : interdite");
        } else {
            let (passages, message) = preparer(v, question);
            e.passages = passages;
            if e.passages.is_empty() {
                garde = Some("entree : aucun passage");
            } else {
                e.demande = Some(empreinte(&format!("{}\n{message}", v.prompt)));
                match self.appeler(v, &message) {
                    Some((texte, modele, jetons)) => (e.brut, e.modele, e.jetons) = (Some(texte), Some(modele), jetons),
                    None => garde = Some("panne"),
                }
            }
        }
        let mut sources = vec![];
        if let Some(brut) = &e.brut {
            sources = e.passages.iter().filter(|i| brut.contains(&format!("[{i}]"))).cloned().collect();
            if contient(brut, &g.sortie) {
                garde = Some("sortie : interdite");
            } else if g.source && sources.is_empty() {
                garde = Some("sortie : sans source");
            }
        }
        e.garde = garde.map(String::from);
        let mut r = json!({"trace": e.trace, "version": v.id, "reponse": if garde.is_some() { Some(&g.repli) } else { e.brut.as_ref() },
            "sources": if garde.is_some() { vec![] } else { sources }, "garde": garde});
        let inattendu = e.modele.as_ref().is_some_and(|m| *m != v.modele);
        if let (true, Some(m)) = (inattendu, &e.modele) {
            r["alerte"] = format!("modèle inattendu : {m} au lieu de {}", v.modele).into();
        }
        writeln!(fs::OpenOptions::new().append(true).create(true).open(&self.journal)?, "{}", json!(e))?;

        let c = self.compteurs.entry(e.version.clone()).or_default();
        c.demandes += 1;
        c.jetons += e.jetons;
        c.modele_inattendu += u64::from(inattendu);
        match garde {
            Some("panne") => c.pannes += 1,
            Some(_) => c.gardes += 1,
            None => {}
        }
        self.mesurer(&e.version, 1, garde.is_some_and(|x| x == "panne" || x.starts_with("sortie")));
        self.traces.insert(e.trace.clone(), e);
        self.signaler(r)
    }

    // --- Les autres ordres ---

    fn noter(&mut self, t: &str, avis: Option<&str>) -> Rendu {
        let Some(e) = self.traces.get_mut(t) else { return refus("trace inconnue") };
        let Some(avis @ ("bon" | "mauvais")) = avis else { return refus("avis : bon ou mauvais") };
        if e.notee {
            return refus("trace déjà notée");
        }
        e.notee = true; // En mémoire seulement : le journal ne se réécrit pas.
        let (version, deja) = (e.version.clone(), e.garde.is_some());
        if avis == "mauvais" {
            self.compteurs.entry(version.clone()).or_default().mauvais += 1;
            self.mesurer(&version, 0, !deja); // Une réponse déjà comptée en échec ne l'est pas deux fois.
        }
        self.signaler(json!({"note": t, "avis": avis}))
    }

    fn rejouer(&self, t: &str) -> Rendu {
        let Some(e) = self.traces.get(t) else { return refus("trace inconnue") };
        if e.demande.is_none() {
            return refus("aucun appel au modèle à rejouer");
        }
        let Some(v) = self.versions.get(&e.version) else { return refus(format!("version {} introuvable", e.version)) };
        let (passages, message) = preparer(v, &e.question);
        let Some((apres, modele, _)) = self.appeler(v, &message) else { return refus("panne") };
        Ok(json!({"rejeu": t, "version": v.id, "meme_demande": passages == e.passages && e.demande == Some(empreinte(&format!("{}\n{message}", v.prompt))),
            "meme_modele": e.modele.as_ref() == Some(&modele), "meme_reponse": e.brut.as_ref() == Some(&apres), "avant": e.brut, "apres": apres}))
    }

    fn ordre(&mut self, ligne: &[u8]) -> Rendu {
        let Ok(o) = serde_json::from_slice::<Value>(ligne) else { return refus("json") };
        if let (Some(q), Some(u)) = (o["question"].as_str(), o["utilisateur"].as_str())
            && !q.trim().is_empty()
        {
            return self.repondre(q, u);
        }
        if let Some(t) = o["retour"].as_str() {
            return self.noter(t, o["avis"].as_str());
        }
        if let Some(t) = o["rejouer"].as_str() {
            return self.rejouer(t);
        }
        let e = self.etat.clone();
        if let Some(c) = o["canari"].as_str() {
            if !self.versions.contains_key(c) {
                return refus("version inconnue");
            }
            if c == e.stable {
                return refus("cette version est déjà en service");
            }
            return match o["part"].as_u64() {
                Some(part @ 1..=99) => self.enregistrer(Etat { canari: Some(c.into()), part: part as u32, ..e }),
                _ => refus("part : de 1 à 99"),
            };
        }
        if o["promouvoir"] == true {
            let Some(canari) = e.canari else { return refus("aucun canari") };
            return self.enregistrer(Etat { stable: canari, precedente: Some(e.stable), canari: None, part: 0 });
        }
        if o["revenir"] == true {
            if e.canari.is_some() {
                return self.enregistrer(Etat { canari: None, part: 0, ..e });
            }
            let Some(p) = e.precedente else { return refus("aucune version précédente") };
            return self.enregistrer(Etat { stable: p, precedente: Some(e.stable), ..e });
        }
        if o["etat"] == true {
            return Ok(json!({"stable": e.stable, "canari": e.canari, "part": e.part, "versions": self.compteurs}));
        }
        refus("ordre inconnu")
    }
}

fn main() -> io::Result<()> {
    let mut relais = Relais::demarrer().unwrap_or_else(|e| {
        eprintln!("démarrage refusé : {e}");
        std::process::exit(2);
    });
    for ligne in io::stdin().lock().split(b'\n') {
        let r = match relais.ordre(&ligne?) {
            Ok(r) => r,
            Err(Echec::Refus(motif)) => json!({"erreur": motif}),
            Err(Echec::Grave(e)) => return Err(e),
        };
        println!("{r}");
    }
    Ok(())
}
