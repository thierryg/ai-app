//! Le meneur d'une conversation vocale : à qui le tour, quelle phrase dire, quand se taire, et combien de temps a passé.
//! Il ne contient ni oreille, ni modèle, ni voix. Il lit ce qui arrive, une ligne JSON par événement, et donne des ordres.
use serde_json::{Value, json};
use std::collections::BTreeSet;
use std::io::{BufRead, Write};
use std::{env, error, fs, io, mem, process};

const BLANCS: [char; 4] = [' ', '\t', '\r', '\n'];
type Ordres = Vec<Value>;

struct Reglages {
    trame: i64,
    seuil: f64,
    seuil_coupure: f64,
    debut: i64,
    coupure: i64,
    silence: i64,
    parole_min: i64,
    silence_max: f64,
    inventions: Vec<String>,
    mots_min: usize,
    premiere_max: usize,
    phrase_max: usize,
    abreviations: Vec<String>,
    memoire: usize,
    secours: String,
}

impl Reglages {
    fn lire(v: &Value) -> Option<Self> {
        let textes = |nom: &str| v[nom].as_array()?.iter().map(|x| x.as_str().map(String::from)).collect::<Option<Vec<_>>>();
        let taille = |nom: &str| usize::try_from(v[nom].as_u64()?).ok();
        Some(Self {
            trame: v["trame_ms"].as_i64()?,
            seuil: v["seuil"].as_f64()?,
            seuil_coupure: v["seuil_coupure"].as_f64()?,
            debut: v["debut_ms"].as_i64()?,
            coupure: v["coupure_ms"].as_i64()?,
            silence: v["silence_ms"].as_i64()?,
            parole_min: v["parole_min_ms"].as_i64()?,
            silence_max: v["silence_max"].as_f64()?,
            inventions: textes("inventions")?,
            mots_min: taille("mots_min")?,
            premiere_max: taille("premiere_max")?,
            phrase_max: taille("phrase_max")?,
            abreviations: textes("abreviations")?,
            memoire: taille("memoire")?,
            secours: v["secours"].as_str()?.into(),
        })
    }
}

struct Lecture {
    phrase: usize,
    t: i64,
    duree: i64,
}

/// Une question, et sa réponse. Il n'y en a jamais deux à la fois.
#[derive(Default)]
struct Tour {
    numero: i64,
    fin_parole: i64,
    t_fin: i64,
    t_texte: Option<i64>,
    t_dire: Option<i64>,
    lu: bool,
    reste: String,
    mots: Vec<String>, // Ce que le modèle a écrit, et qui n'est pas encore une phrase.
    phrases: Vec<String>,
    finies: usize,
    joue: Option<Lecture>,
    complet: bool,
}

impl Tour {
    // ---- Du texte qui coule aux phrases à dire ----
    fn jeton(&mut self, r: &Reglages, t: i64, texte: &str) -> Ordres {
        self.reste.push_str(texte);
        let mut ordres = vec![];
        while let Some((mot, suite)) = self.reste.split_once(BLANCS) {
            let (mot, suite) = (mot.to_string(), suite.to_string());
            self.reste = suite;
            ordres.extend(self.mot(r, t, &mot));
        }
        ordres
    }

    fn mot(&mut self, r: &Reglages, t: i64, brut: &str) -> Option<Value> {
        let mot = brut.replace(['*', '#', '`'], "");
        if mot.is_empty() || mot == "-" {
            return None;
        }
        self.mots.push(mot.clone());
        let n = self.mots.len();
        let sans_signe = mot.strip_suffix(['.', '!', '?', '…']);
        let liste = n == 1 && sans_signe.is_some_and(|m| !m.is_empty() && m.bytes().all(|c| c.is_ascii_digit())); // « 1. » ouvre une liste.
        if sans_signe.is_some() && !r.abreviations.contains(&mot) && !liste && n >= r.mots_min {
            return Some(self.dire(t, n));
        }
        if n < if self.phrases.is_empty() { r.premiere_max } else { r.phrase_max } {
            return None;
        }
        let virgule = self.mots.iter().enumerate().rposition(|(i, m)| m.ends_with([',', ';', ':']) && i + 1 >= r.mots_min);
        Some(self.dire(t, virgule.map_or(n, |i| i + 1)))
    }

    fn dire(&mut self, t: i64, n: usize) -> Value {
        let phrase = self.mots.drain(..n).collect::<Vec<_>>().join(" ");
        self.phrases.push(phrase.clone());
        self.t_dire.get_or_insert(t);
        json!({"ordre": "dire", "t": t, "tour": self.numero, "phrase": self.phrases.len(), "texte": phrase})
    }

    fn secourir(&mut self, r: &Reglages, t: i64) -> Value {
        self.reste.clear();
        self.mots = mots(&r.secours);
        self.dire(t, self.mots.len())
    }

    fn terminer(&mut self, r: &Reglages, t: i64) -> Ordres {
        let reste = mem::take(&mut self.reste);
        let mut ordres: Ordres = self.mot(r, t, &reste).into_iter().collect();
        if !self.mots.is_empty() {
            ordres.push(self.dire(t, self.mots.len()));
        }
        if self.phrases.is_empty() {
            ordres.push(self.secourir(r, t));
        }
        self.complet = true;
        ordres
    }

    // ---- La voix : ce qui est vraiment sorti du haut-parleur ----
    fn lire(&mut self, t: i64, phrase: usize, duree: i64) -> Result<Ordres, String> {
        if self.joue.is_some() || phrase != self.finies + 1 || phrase > self.phrases.len() {
            return Err("lecture inattendue".into());
        }
        self.joue = Some(Lecture { phrase, t, duree });
        if mem::replace(&mut self.lu, true) {
            return Ok(vec![]);
        }
        let (texte, dire) = (self.t_texte.unwrap_or(t), self.t_dire.unwrap_or(t));
        Ok(vec![json!({"ordre": "latence", "t": t, "tour": self.numero, "attente": self.t_fin - self.fin_parole, "transcription": texte - self.t_fin,
            "modele": dire - texte, "voix": t - dire, "total": t - self.fin_parole})])
    }

    /// Ce que la personne a entendu. La phrase coupée : autant de mots que de temps écoulé.
    fn entendu(&self, t: i64) -> String {
        let mut entendu: Vec<&str> = self.phrases[..self.finies].iter().map(String::as_str).collect();
        if let Some(j) = &self.joue {
            let mots: Vec<&str> = self.phrases[j.phrase - 1].split(' ').collect();
            let n = (mots.len() as i64 * (t - j.t) / j.duree).min(mots.len() as i64);
            entendu.extend(&mots[..n as usize]);
        }
        entendu.join(" ")
    }
}

struct Meneur {
    r: Reglages,
    t: i64,
    parole: bool,
    voix: i64,
    silence: i64,
    debut: i64,
    fin: i64,
    tour: Option<Tour>,
    numero: i64,
    attendus: BTreeSet<i64>,
    messages: Vec<(&'static str, String)>,
    interrompus: i64,
    ignores: i64,
}

fn mots(texte: &str) -> Vec<String> {
    texte.split(BLANCS).filter(|m| !m.is_empty()).map(String::from).collect()
}

impl Meneur {
    // ---- À qui le tour ? ----
    fn son(&mut self, t: i64, voix: f64) -> Ordres {
        let parle = self.tour.as_ref().is_some_and(|x| x.joue.is_some());
        let voix = voix >= if parle && !self.parole { self.r.seuil_coupure } else { self.r.seuil }; // Il s'entend lui-même : on exige plus.
        match (self.parole, voix) {
            (true, true) => (self.silence, self.fin) = (0, t + self.r.trame),
            (true, false) => {
                self.silence += self.r.trame;
                if self.silence >= self.r.silence {
                    return vec![self.finir_parole(t)];
                }
            }
            (false, false) => self.voix = 0,
            (false, true) => {
                if self.voix == 0 {
                    self.debut = t;
                }
                self.voix += self.r.trame;
                if self.voix >= if self.tour.is_some() { self.r.coupure } else { self.r.debut } { // Une toux ne coupe pas une réponse.
                    (self.parole, self.voix, self.silence, self.fin) = (true, 0, 0, t + self.r.trame);
                    let mut ordres: Ordres = self.interrompre(t).into_iter().collect();
                    ordres.push(json!({"ordre": "ecouter", "t": t, "debut": self.debut}));
                    return ordres;
                }
            }
        }
        vec![]
    }

    fn finir_parole(&mut self, t: i64) -> Value {
        self.parole = false;
        if self.fin - self.debut < self.r.parole_min {
            return self.ignorer(t, "trop court");
        }
        self.numero += 1;
        self.tour = Some(Tour { numero: self.numero, fin_parole: self.fin, t_fin: t, ..Tour::default() });
        self.attendus.insert(self.numero);
        json!({"ordre": "transcrire", "t": t, "tour": self.numero, "debut": self.debut, "fin": self.fin})
    }

    fn ignorer(&mut self, t: i64, raison: &str) -> Value {
        self.ignores += 1;
        json!({"ordre": "ignorer", "t": t, "raison": raison})
    }

    fn interrompre(&mut self, t: i64) -> Option<Value> {
        let tour = self.tour.take()?;
        self.interrompus += 1;
        let entendu = tour.entendu(t);
        self.retenir("assistant", &entendu);
        Some(json!({"ordre": "taire", "t": t, "tour": tour.numero, "entendu": entendu}))
    }

    // ---- La mémoire : ce qui a été dit et entendu, pas ce qui a été écrit ----
    fn retenir(&mut self, role: &'static str, texte: &str) {
        if texte.is_empty() {
            return;
        }
        match self.messages.last_mut() {
            Some((r, deja)) if *r == role => *deja = format!("{deja} {texte}"),
            _ => self.messages.push((role, texte.into())),
        }
        while self.messages.len() > self.r.memoire || self.messages.first().is_some_and(|m| m.0 != "user") {
            self.messages.remove(0);
        }
    }

    fn texte(&mut self, t: i64, n: i64, brut: &str, silence: f64) -> Ordres {
        if !self.attendus.remove(&n) {
            return vec![];
        }
        let texte = mots(brut).join(" ");
        let bas = texte.to_ascii_lowercase();
        let raison = if texte.is_empty() {
            Some("vide")
        } else if silence > self.r.silence_max {
            Some("silence")
        } else {
            self.r.inventions.iter().any(|i| bas.contains(i)).then_some("invention")
        };
        if let Some(raison) = raison {
            self.tour.take_if(|x| x.numero == n);
            return vec![self.ignorer(t, raison)];
        }
        self.retenir("user", &texte);
        let Some(tour) = self.tour.as_mut().filter(|x| x.numero == n) else {
            return vec![]; // La personne a repris la parole : son début de phrase compte encore.
        };
        tour.t_texte = Some(t);
        let messages: Ordres = self.messages.iter().map(|(r, x)| json!({"role": r, "texte": x})).collect();
        vec![json!({"ordre": "demander", "t": t, "tour": n, "messages": messages})]
    }

    fn clore(&mut self, t: i64) -> Option<Value> {
        let tour = self.tour.take_if(|x| x.complet && x.finies == x.phrases.len())?;
        self.retenir("assistant", &tour.phrases.join(" "));
        Some(json!({"ordre": "fini", "t": t, "tour": tour.numero}))
    }

    // ---- Les événements ----
    fn traiter(&mut self, ligne: &str) -> Result<Ordres, String> {
        let o: Value = serde_json::from_str(ligne).map_err(|_| "illisible")?;
        let entier = |c: &str, minimum: i64| o[c].as_i64().filter(|v| *v >= minimum).ok_or(format!("champ invalide : {c}"));
        let part = |c: &str| o[c].as_f64().filter(|v| (0.0..=1.0).contains(v)).ok_or(format!("champ invalide : {c}"));
        let texte = |c: &str| o[c].as_str().ok_or(format!("champ invalide : {c}"));
        let genre = o["type"].as_str().filter(|g| ["son", "texte", "jeton", "fin", "panne", "lecture"].contains(g)).ok_or("type inconnu")?;
        let t = entier("t", 0)?;
        let avancer = |maintenant: &mut i64| if t < *maintenant { Err("temps en arrière".to_string()) } else { *maintenant = t; Ok(()) };
        if genre == "son" {
            let voix = part("voix")?;
            avancer(&mut self.t)?;
            return Ok(self.son(t, voix));
        }
        let numero = entier("tour", 1)?;
        if genre == "texte" {
            let (texte, silence) = (texte("texte")?, part("silence")?);
            avancer(&mut self.t)?;
            return Ok(self.texte(t, numero, texte, silence));
        }
        let morceau = if genre == "jeton" { texte("texte")? } else { "" };
        let (mut phrase, mut duree) = (0, None);
        if genre == "lecture" {
            phrase = usize::try_from(entier("phrase", 1)?).map_err(|_| "champ invalide : phrase")?;
            duree = match o["etat"].as_str() {
                Some("debut") => Some(entier("duree", 1)?),
                Some("fin") => None,
                _ => return Err("champ invalide : etat".into()),
            };
        }
        avancer(&mut self.t)?;
        let Some(tour) = self.tour.as_mut().filter(|x| x.numero == numero) else {
            return Ok(vec![]); // Un tour déjà coupé : ses restes n'intéressent plus personne.
        };
        if tour.t_texte.is_none() && genre != "panne" {
            return Err("réponse avant la question".into());
        }
        if tour.complet && genre != "lecture" {
            return Err("réponse déjà complète".into());
        }
        let mut ordres = vec![];
        match (genre, duree) {
            ("jeton", _) => return Ok(tour.jeton(&self.r, t, morceau)),
            ("panne", _) => {
                self.attendus.remove(&numero);
                tour.t_texte.get_or_insert(t);
                tour.complet = true;
                return Ok(vec![tour.secourir(&self.r, t)]);
            }
            ("lecture", Some(duree)) => return tour.lire(t, phrase, duree),
            ("lecture", None) => {
                tour.joue.take_if(|j| j.phrase == phrase).ok_or("lecture inattendue")?;
                tour.finies += 1;
            }
            _ => ordres = tour.terminer(&self.r, t),
        }
        ordres.extend(self.clore(t));
        Ok(ordres)
    }
}

fn main() -> Result<(), Box<dyn error::Error>> {
    let r = Reglages::lire(&serde_json::from_slice(&fs::read(env::var("CONVERSATION")?)?)?).ok_or("CONVERSATION : réglage absent ou mal formé")?;
    if r.coupure < r.parole_min { // Sinon, un bruit couperait la réponse, puis serait ignoré : plus personne ne parlerait.
        eprintln!("coupure_ms doit valoir au moins parole_min_ms");
        process::exit(2);
    }
    let mut m = Meneur { r, t: 0, parole: false, voix: 0, silence: 0, debut: 0, fin: 0, tour: None, numero: 0, attendus: BTreeSet::new(), messages: vec![], interrompus: 0, ignores: 0 };
    let mut sortie = io::stdout().lock();
    for (n, ligne) in io::stdin().lock().split(b'\n').enumerate() {
        let ligne = ligne?;
        if ligne.trim_ascii().is_empty() {
            continue;
        }
        for o in m.traiter(&String::from_utf8_lossy(&ligne)).unwrap_or_else(|e| vec![json!({"erreur": format!("ligne {} : {e}", n + 1)})]) {
            writeln!(sortie, "{o}")?;
        }
        sortie.flush()?;
    }
    writeln!(sortie, "{}", json!({"ordre": "bilan", "tours": m.numero, "interrompus": m.interrompus, "ignores": m.ignores}))?;
    Ok(())
}
