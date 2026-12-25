//! Un superviseur d'agents : il décide, il compte, il arrête, il sait annuler. Une ligne JSON entre, une ligne JSON sort.
//! Le journal est la seule mémoire. Au démarrage, on le relit : l'état se refait, arrêt d'urgence compris.
use serde_json::{Map, Value, json};
use std::collections::HashMap;
use std::io::{BufRead, Write};
use std::{env, fs, io, process};

const NIVEAUX: [[&str; 3]; 5] = [
    ["demander", "refuser", "refuser"],
    ["faire", "demander", "refuser"],
    ["faire", "demander", "demander"],
    ["faire", "faire", "demander"],
    ["faire", "faire", "faire"],
];

struct Agent {
    niveau: u64,
    suite: u64,
    incidents: u64,
}

struct Mission {
    nom: String,
    agent: String,
    etat: String,
    debut: u64,
    jetons: u64,
    actions: u64,
    vus: HashMap<String, u64>,
}

struct Action {
    mission: String,
    outil: String,
    cible: String,
    etat: &'static str,
    avant: String,
}

struct Superviseur {
    politique: Value,
    journal: String,
    agents: HashMap<String, Agent>,
    missions: Vec<Mission>,
    actions: Vec<Action>,
    arret: Option<String>,
}

type Reponse = Result<Value, String>;

fn refus<T>(texte: impl Into<String>) -> Result<T, String> {
    Err(texte.into())
}

/// Un champ déjà validé : texte vide ou zéro s'il est facultatif et absent.
fn texte<'a>(o: &'a Value, champ: &str) -> &'a str {
    o[champ].as_str().unwrap_or("")
}
fn entier(o: &Value, champ: &str) -> u64 {
    o[champ].as_u64().unwrap_or(0)
}
fn vrai(o: &Value, champ: &str) -> bool {
    o[champ].as_bool().unwrap_or(false)
}

fn permis(cible: &str, perimetre: &Value) -> bool {
    perimetre.as_array().is_some_and(|l| {
        l.iter().filter_map(Value::as_str).any(|p| match p.strip_suffix('*') {
            Some(debut) => cible.starts_with(debut),
            None => cible == p,
        })
    })
}

impl Superviseur {
    fn classe(&self, outil: &str) -> Option<&str> {
        self.politique["outils"].get(outil)?["classe"].as_str()
    }

    // ---- L'état ne change qu'ici, à partir d'un fait écrit. None : le fait ne correspond à rien ----
    fn appliquer(&mut self, f: &Value) -> Option<()> {
        let nom = |c: &str| f[c].as_str().map(String::from);
        let numero = || usize::try_from(f["numero"].as_u64()?).ok()?.checked_sub(1);
        match f["fait"].as_str()? {
            "mission" => self.missions.push(Mission {
                nom: nom("mission")?,
                agent: nom("agent").filter(|a| self.agents.contains_key(a))?,
                etat: "ouverte".into(),
                debut: f["t"].as_u64()?,
                jetons: 0,
                actions: 0,
                vus: HashMap::new(),
            }),
            "action" => {
                let m = self.missions.iter_mut().find(|m| Some(m.nom.as_str()) == f["mission"].as_str())?;
                m.jetons += f["jetons"].as_u64()?;
                m.actions += 1;
                *m.vus.entry(nom("signature")?).or_default() += 1;
                let etat = match f["verdict"].as_str()? {
                    "faire" => "permise",
                    "demander" => "attente",
                    _ => "refusee",
                };
                self.actions.push(Action { mission: nom("mission")?, outil: nom("outil")?, cible: nom("cible")?, etat, avant: String::new() });
            }
            "accord" => self.actions.get_mut(numero()?)?.etat = if f["oui"].as_bool()? { "permise" } else { "refusee" },
            "resultat" => {
                let ok = f["ok"].as_bool()?;
                let a = self.actions.get_mut(numero()?)?;
                a.etat = if ok { "faite" } else { "ratee" };
                a.avant = nom("avant")?;
                let (mission, outil) = (a.mission.clone(), a.outil.clone());
                if ok && self.classe(&outil) != Some("lecture") {
                    // Le monde a changé : relire n'est plus tourner en rond. Refaire, si.
                    let outils = &self.politique["outils"];
                    let lecture = |s: &String| s.split(' ').next().is_some_and(|o| outils[o]["classe"] == "lecture");
                    self.missions.iter_mut().find(|m| m.nom == mission)?.vus.retain(|s, _| !lecture(s));
                }
            }
            "annulee" => self.actions.get_mut(numero()?)?.etat = if f["ok"].as_bool()? { "annulee" } else { "faite" },
            "fin" => {
                let m = self.missions.iter_mut().find(|m| Some(m.nom.as_str()) == f["mission"].as_str())?;
                m.etat = nom("etat")?;
                let a = self.agents.get_mut(&m.agent)?;
                a.suite = if m.etat == "reussie" { a.suite + 1 } else { 0 };
            }
            "incident" => {
                let a = self.agents.get_mut(f["agent"].as_str()?)?;
                *a = Agent { niveau: a.niveau.saturating_sub(1).max(1), suite: 0, incidents: a.incidents + 1 };
            }
            "niveau" => {
                let a = self.agents.get_mut(f["agent"].as_str()?)?;
                (a.niveau, a.suite) = (f["vers"].as_u64()?, 0);
            }
            "arret" => self.arret = Some(nom("par")?),
            "reprise" => self.arret = None,
            _ => return None,
        }
        Some(())
    }

    fn noter(&mut self, f: Value) {
        let ecrire = || fs::OpenOptions::new().append(true).create(true).open(&self.journal)?.write_all(format!("{f}\n").as_bytes());
        if let Err(e) = ecrire() {
            mourir(&format!("journal : {e}")); // Sans mémoire, on ne surveille plus rien.
        }
        self.appliquer(&f).expect("un fait que nous venons d'écrire");
    }

    // ---- Les ordres ----
    fn mission(&self, nom: &str, etat: Option<&str>) -> Result<&Mission, String> {
        match self.missions.iter().find(|m| m.nom == nom) {
            None => refus("mission inconnue"),
            Some(m) if etat.is_some_and(|e| e != m.etat) => refus(format!("mission {}", m.etat)),
            Some(m) => Ok(m),
        }
    }

    fn action(&self, numero: u64, etat: &str) -> Result<&Action, String> {
        match usize::try_from(numero).ok().and_then(|n| n.checked_sub(1)).and_then(|n| self.actions.get(n)) {
            None => refus("action inconnue"),
            Some(a) if a.etat != etat => refus(format!("action {}", a.etat)),
            Some(a) => Ok(a),
        }
    }

    /// Un verdict et sa raison. Du plus grave au plus fin : la première règle qui répond a raison.
    fn juger(&self, m: &Mission, o: &Value, signature: &str) -> (&'static str, String) {
        let regles = &self.politique["agents"][&m.agent];
        let budget = &regles["budget"];
        if m.actions + 1 > entier(budget, "actions") {
            return ("arreter", "budget : actions".into());
        }
        if m.jetons.saturating_add(entier(o, "jetons")) > entier(budget, "jetons") {
            return ("arreter", "budget : jetons".into());
        }
        if entier(o, "t").saturating_sub(m.debut) > entier(budget, "secondes") {
            return ("arreter", "budget : temps".into());
        }
        if m.vus.get(signature).unwrap_or(&0) + 1 >= entier(&self.politique, "boucle") {
            return ("arreter", "boucle".into());
        }
        let Some(classe) = self.classe(texte(o, "outil")) else { return ("refuser", "outil inconnu".into()) };
        if !permis(texte(o, "cible"), &regles["perimetre"]) && !(classe == "lecture" && permis(texte(o, "cible"), &regles["voir"])) {
            return ("refuser", "hors du périmètre".into());
        }
        let niveau = self.agents[&m.agent].niveau;
        let colonne = match classe {
            "lecture" => 0,
            "reversible" => 1,
            _ => 2, // Une classe mal écrite est traitée comme la plus dangereuse.
        };
        let verdict = NIVEAUX[niveau.clamp(1, 5) as usize - 1][colonne];
        (verdict, if verdict == "faire" { String::new() } else { format!("niveau {niveau}, action {classe}") })
    }

    /// Ce qu'il faut défaire, du dernier au premier. L'état d'avant voyage avec chaque ligne.
    fn plan(&self, nom: &str) -> (Vec<Value>, Vec<Value>) {
        let (mut gestes, mut restent) = (vec![], vec![]);
        for (i, a) in self.actions.iter().enumerate().rev().filter(|(_, a)| a.mission == nom && a.etat == "faite") {
            match self.classe(&a.outil) {
                Some("lecture") => {}
                Some("reversible") => gestes.push(json!({"numero": i + 1, "outil": self.politique["outils"][&a.outil]["inverse"], "cible": a.cible, "avant": a.avant})),
                _ => restent.push(json!({"numero": i + 1, "outil": a.outil, "cible": a.cible})),
            }
        }
        (gestes, restent)
    }

    fn faire(&mut self, nom: &str, o: &Value) -> Reponse {
        let (t, sujet, numero) = (entier(o, "t"), texte(o, nom), entier(o, nom));
        Ok(match nom {
            "ouvrir" => {
                let agent = texte(o, "agent");
                if let Some(par) = &self.arret {
                    return refus(format!("arrêt d'urgence, par {par}"));
                }
                let Some(a) = self.agents.get(agent) else { return refus("agent inconnu") };
                let niveau = a.niveau;
                if self.mission(sujet, None).is_ok() {
                    return refus("mission déjà ouverte");
                }
                self.noter(json!({"fait": "mission", "t": t, "mission": sujet, "agent": agent}));
                json!({"niveau": niveau})
            }
            "agir" => {
                let m = self.mission(sujet, Some("ouverte"))?;
                let (outil, cible, arguments) = (texte(o, "outil"), texte(o, "cible"), texte(o, "arguments"));
                let signature = format!("{outil} {cible} {arguments}");
                let (verdict, raison) = self.juger(m, o, &signature);
                self.noter(json!({"fait": "action", "t": t, "mission": sujet, "outil": outil, "cible": cible, "arguments": arguments,
                                  "jetons": entier(o, "jetons"), "signature": signature, "verdict": verdict, "raison": raison}));
                if verdict == "arreter" {
                    self.noter(json!({"fait": "fin", "t": t, "mission": sujet, "etat": "arretee"}));
                }
                json!({"numero": self.actions.len(), "verdict": verdict, "raison": raison})
            }
            "accord" => {
                self.mission(&self.action(numero, "attente")?.mission, Some("ouverte"))?;
                self.noter(json!({"fait": "accord", "t": t, "numero": numero, "oui": vrai(o, "oui"), "par": texte(o, "par")}));
                json!({"verdict": if vrai(o, "oui") { "faire" } else { "refuser" }})
            }
            "resultat" => {
                self.action(numero, "permise")?; // Même après un arrêt : ce qui est parti doit être raconté.
                self.noter(json!({"fait": "resultat", "t": t, "numero": numero, "ok": vrai(o, "ok"), "avant": texte(o, "avant")}));
                json!({"note": true})
            }
            "annuler" => {
                self.mission(sujet, None)?;
                let (gestes, irreversibles) = self.plan(sujet);
                json!({"gestes": gestes, "irreversibles": irreversibles})
            }
            "annulee" => {
                let a = self.action(numero, "faite")?;
                if self.classe(&a.outil) != Some("reversible") {
                    return refus("action irréversible");
                }
                let mission = a.mission.clone();
                self.noter(json!({"fait": "annulee", "t": t, "numero": numero, "ok": vrai(o, "ok")}));
                json!({"reste": self.plan(&mission).0.len()})
            }
            "fermer" => {
                self.mission(sujet, Some("ouverte"))?;
                if self.actions.iter().any(|a| a.mission == sujet && ["attente", "permise"].contains(&a.etat)) {
                    return refus("une action est encore en cours");
                }
                let etat = if vrai(o, "reussie") { "reussie" } else { "ratee" };
                self.noter(json!({"fait": "fin", "t": t, "mission": sujet, "etat": etat}));
                json!({"etat": etat})
            }
            "incident" => {
                // Un dégât constaté après coup, même sur une mission « réussie ». L'agent descend d'un niveau.
                let agent = self.mission(sujet, None)?.agent.clone();
                self.noter(json!({"fait": "incident", "t": t, "mission": sujet, "agent": agent, "quoi": texte(o, "quoi")}));
                json!({"agent": agent, "niveau": self.agents[&agent].niveau})
            }
            "promouvoir" => {
                let Some(a) = self.agents.get(sujet) else { return refus("agent inconnu") };
                let plafond = entier(&self.politique["agents"][sujet], "plafond");
                let voulu = entier(&self.politique["promotion"], "reussites");
                if a.niveau >= plafond {
                    return refus(format!("plafond atteint : {plafond}"));
                }
                if a.suite < voulu {
                    return refus(format!("{} réussites de suite, il en faut {voulu}", a.suite));
                }
                let vers = a.niveau + 1;
                self.noter(json!({"fait": "niveau", "t": t, "agent": sujet, "vers": vers, "par": texte(o, "par")}));
                json!({"niveau": vers})
            }
            "arreter" => {
                self.noter(json!({"fait": "arret", "t": t, "par": sujet, "motif": texte(o, "motif")}));
                let arretees: Vec<String> = self.missions.iter().filter(|m| m.etat == "ouverte").map(|m| m.nom.clone()).collect();
                for n in &arretees {
                    self.noter(json!({"fait": "fin", "t": t, "mission": n, "etat": "arretee"}));
                }
                let en_cours: Vec<usize> = (1..).zip(&self.actions).filter(|(_, a)| a.etat == "permise").map(|(i, _)| i).collect();
                json!({"arretees": arretees, "en_cours": en_cours})
            }
            "reprendre" => {
                match self.arret.as_deref() {
                    None => return refus("aucun arrêt en cours"),
                    Some(par) if par == sujet => return refus("une autre personne doit décider de la reprise"),
                    Some(_) => {}
                }
                self.noter(json!({"fait": "reprise", "t": t, "par": sujet}));
                json!({"repris": true})
            }
            _ => {
                let agents: Map<String, Value> =
                    self.agents.iter().map(|(n, a)| (n.clone(), json!({"niveau": a.niveau, "suite": a.suite, "incidents": a.incidents}))).collect();
                let missions: Map<String, Value> = self.missions.iter().map(|m| (m.nom.clone(), json!(m.etat))).collect();
                json!({"arret": self.arret, "agents": agents, "missions": missions})
            }
        })
    }

    fn traiter(&mut self, ligne: &[u8]) -> Reponse {
        let Ok(o) = serde_json::from_slice::<Value>(ligne) else { return refus("ordre illisible") };
        let Some((nom, champs)) = ORDRES.iter().find(|(n, _)| o.get(n).is_some()) else { return refus("ordre inconnu") };
        valider(&o, champs)?;
        self.faire(nom, &o)
    }
}

/// Le nom de l'ordre, puis ses champs : e entier, s texte, S texte peut-être vide, b booléen, ? facultatif.
const ORDRES: [(&str, &str); 12] = [
    ("ouvrir", "s:ouvrir s:agent e:t"),
    ("agir", "s:agir s:outil s:cible e:t ?S:arguments ?e:jetons"),
    ("accord", "e:accord b:oui s:par e:t"),
    ("resultat", "e:resultat b:ok e:t ?S:avant"),
    ("annuler", "s:annuler"),
    ("annulee", "e:annulee b:ok e:t"),
    ("fermer", "s:fermer b:reussie e:t"),
    ("incident", "s:incident s:quoi e:t"),
    ("promouvoir", "s:promouvoir s:par e:t"),
    ("arreter", "s:arreter s:motif e:t"),
    ("reprendre", "s:reprendre e:t"),
    ("etat", ""),
];

fn valider(o: &Value, champs: &str) -> Result<(), String> {
    for (genre, nom) in champs.split_whitespace().filter_map(|c| c.split_once(':')) {
        let bon = match (genre.strip_prefix('?'), o.get(nom)) {
            (Some(_), None) => true,
            (_, None) => false,
            (facultatif, Some(v)) => match facultatif.unwrap_or(genre) {
                "e" => v.is_u64(),
                "b" => v.is_boolean(),
                "S" => v.is_string(),
                _ => v.as_str().is_some_and(|t| !t.is_empty()),
            },
        };
        if !bon {
            return refus(format!("champ invalide : {nom}"));
        }
    }
    Ok(())
}

fn mourir(texte: &str) -> ! {
    eprintln!("{texte}");
    process::exit(2)
}

fn main() -> io::Result<()> {
    let politique: Value = serde_json::from_slice(&fs::read(env::var("POLITIQUE").unwrap_or_default())?)?;
    let agents = politique["agents"].as_object().into_iter().flatten().map(|(n, a)| (n.clone(), Agent { niveau: entier(a, "niveau"), suite: 0, incidents: 0 })).collect();
    let mut s = Superviseur { politique, journal: env::var("JOURNAL").unwrap_or_default(), agents, missions: vec![], actions: vec![], arret: None };
    let passe = match fs::read(&s.journal) {
        Err(e) if e.kind() == io::ErrorKind::NotFound => vec![],
        autre => autre?,
    };
    for (i, l) in passe.split(|&b| b == b'\n').enumerate().filter(|(_, l)| !l.is_empty()) {
        if serde_json::from_slice(l).ok().and_then(|f| s.appliquer(&f)).is_none() {
            mourir(&format!("journal illisible, ligne {}", i + 1));
        }
    }
    let mut sortie = io::stdout().lock();
    for l in io::stdin().lock().split(b'\n') {
        let l = l?;
        if !l.trim_ascii().is_empty() {
            writeln!(sortie, "{}", s.traiter(&l).unwrap_or_else(|e| json!({"erreur": e})))?;
            sortie.flush()?;
        }
    }
    Ok(())
}
