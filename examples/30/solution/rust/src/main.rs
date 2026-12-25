//! Un veilleur : il apprend l'habitude, voit ce qui s'en écarte, regroupe les alertes, et classe les causes avec leurs preuves.
//! Il ne répare rien. Il propose un geste à une personne, ou explique pourquoi il n'en propose pas.
use serde_json::{Value, json};
use std::cmp::Reverse;
use std::collections::{BTreeMap, BTreeSet, HashMap};
use std::io::{BufRead, Write};
use std::{env, error, fs, io};

const HEURE: i64 = 3600;
const SEMAINE: i64 = 7 * 86400;

struct Reglages {
    seuil: f64,
    plancher: f64,
    suite: i64,
    minimum: usize,
    memoire: i64,
    fenetre: i64,
    retard: i64,
    marge: i64,
    causes: usize,
}

struct Maintenance {
    services: Vec<String>,
    debut: i64,
    duree: i64,
}

struct Runbook {
    nom: String,
    service: String,
    alerte: String,
    outil: String,
}

#[derive(Clone, Copy)]
struct Repere {
    centre: f64,
    echelle: f64,
}

#[derive(Default)]
struct Serie {
    cases: HashMap<i64, Vec<(i64, f64)>>,
    suite: i64,
    repere: Option<(i64, Option<Repere>)>, // L'heure du calcul, et son résultat. None : pas assez de passé.
}

struct Incident {
    debut: i64,
    fin: i64,
    alertes: i64,
    services: BTreeMap<String, BTreeMap<String, i64>>, // Service, puis alerte, puis première apparition.
}

impl Incident {
    fn noter(&mut self, service: &str, nom: &str, t: i64) {
        let premiere = self.services.entry(service.into()).or_default().entry(nom.into()).or_insert(t);
        *premiere = t.min(*premiere);
    }
}

struct Changement {
    quoi: String,
    service: String,
    t: i64,
}

struct Cause {
    service: String,
    points: i64,
    pour: Vec<String>,
    contre: Vec<String>,
}

struct Veilleur {
    services: BTreeMap<String, Vec<String>>,
    sous: BTreeMap<String, BTreeSet<String>>, // Tout ce dont un service dépend, de près ou de loin.
    r: Reglages,
    maintenances: Vec<Maintenance>,
    runbooks: Vec<Runbook>,
    series: HashMap<(String, String), Serie>,
    incidents: Vec<Incident>,
    changements: Vec<Changement>,
    silence: i64,
    t: i64,
}

fn mediane(mut v: Vec<f64>) -> f64 {
    v.sort_by(f64::total_cmp);
    let m = v.len() / 2;
    if v.len() % 2 == 1 { v[m] } else { (v[m - 1] + v[m]) / 2.0 }
}

/// Le même dans tous les langages.
fn arrondi(x: f64) -> f64 {
    (x * 10.0 + 0.5).floor() / 10.0
}

fn texte(o: &Value, champ: &str) -> String {
    o[champ].as_str().unwrap_or_default().into()
}
fn entier(o: &Value, champ: &str) -> i64 {
    o[champ].as_i64().unwrap_or(0)
}
fn textes(o: &Value) -> Vec<String> {
    o.as_array().into_iter().flatten().filter_map(Value::as_str).map(String::from).collect()
}

fn descendre(services: &BTreeMap<String, Vec<String>>, service: &str) -> BTreeSet<String> {
    let (mut vus, mut pile) = (BTreeSet::new(), services[service].clone());
    while let Some(s) = pile.pop() {
        if vus.insert(s.clone()) {
            pile.extend(services.get(&s).into_iter().flatten().cloned());
        }
    }
    vus
}

impl Veilleur {
    fn nouveau(t: &Value) -> Self {
        let r = &t["reglages"];
        let services: BTreeMap<_, _> = t["services"].as_object().into_iter().flatten().map(|(s, d)| (s.clone(), textes(d))).collect();
        let liste = |nom: &str| t[nom].as_array().cloned().unwrap_or_default();
        Veilleur {
            sous: services.keys().map(|s| (s.clone(), descendre(&services, s))).collect(),
            services,
            r: Reglages {
                seuil: r["seuil"].as_f64().unwrap_or(6.0),
                plancher: r["plancher"].as_f64().unwrap_or(0.0),
                suite: entier(r, "suite"),
                minimum: entier(r, "minimum").max(1) as usize,
                memoire: entier(r, "memoire"),
                fenetre: entier(r, "fenetre"),
                retard: entier(r, "retard"),
                marge: entier(r, "marge"),
                causes: entier(r, "causes") as usize,
            },
            maintenances: liste("maintenances").iter().map(|m| Maintenance { services: textes(&m["services"]), debut: entier(m, "debut"), duree: entier(m, "duree") }).collect(),
            runbooks: liste("runbooks").iter().map(|b| Runbook { nom: texte(b, "nom"), service: texte(b, "service"), alerte: texte(b, "alerte"), outil: texte(b, "outil") }).collect(),
            series: HashMap::new(),
            incidents: vec![],
            changements: vec![],
            silence: 0,
            t: 0,
        }
    }

    // ---- Détecter : comparer à la même heure de la même journée, les semaines d'avant ----
    fn mesurer(&mut self, service: &str, mesure: &str, t: i64, valeur: &Value) -> Vec<Value> {
        let v = valeur.as_f64().unwrap_or(0.0);
        let (heure, semaine) = (t / HEURE, t / SEMAINE);
        let s = self.series.entry((service.into(), mesure.into())).or_default();
        let points = s.cases.entry(heure % 168).or_default();
        let repere = match s.repere {
            Some((h, r)) if h == heure => r,
            _ => {
                let passe = points.iter().filter(|(q, _)| (semaine - self.r.memoire..semaine).contains(q)).map(|p| p.1).collect();
                let r = reperer(passe, &self.r);
                s.repere = Some((heure, r));
                r
            }
        };
        points.push((semaine, v));
        let Some(Repere { centre, echelle }) = repere else { return vec![] }; // Pas assez de passé : on se tait, plutôt que d'inventer.
        let ecart = (v - centre) / echelle;
        s.suite = if ecart.abs() >= self.r.seuil { s.suite + 1 } else { 0 };
        let suite = s.suite;
        if suite < self.r.suite {
            return vec![];
        }
        self.alerter(service, mesure, t);
        if suite > self.r.suite {
            return vec![]; // Déjà dit.
        }
        vec![json!({"alerte": mesure, "service": service, "t": t, "v": valeur, "attendu": arrondi(centre), "ecart": arrondi(ecart)})]
    }

    // ---- Regrouper ----
    fn en_maintenance(&self, service: &str, t: i64) -> bool {
        self.maintenances.iter().any(|m| (t - m.debut).rem_euclid(SEMAINE) < m.duree && m.services.iter().any(|s| s == service))
    }

    /// L'un dépend de l'autre, ou les deux s'appuient directement sur le même service.
    fn lies(&self, a: &str, b: &str) -> bool {
        a == b || self.sous[a].contains(b) || self.sous[b].contains(a) || self.services[a].iter().any(|s| self.services[b].contains(s))
    }

    fn alerter(&mut self, service: &str, nom: &str, t: i64) {
        if self.en_maintenance(service, t) {
            self.silence += 1;
            return;
        }
        let proches: Vec<usize> = (0..self.incidents.len())
            .filter(|&n| t - self.incidents[n].fin <= self.r.fenetre && self.incidents[n].services.keys().any(|s| self.lies(service, s)))
            .collect();
        let n = match proches.split_first() {
            None => {
                self.incidents.push(Incident { debut: t, fin: t, alertes: 0, services: BTreeMap::new() });
                self.incidents.len() - 1
            }
            Some((&premier, autres)) => {
                for &autre in autres.iter().rev() {
                    let x = self.incidents.remove(autre); // Cette alerte fait le pont : c'était le même incident.
                    let i = &mut self.incidents[premier];
                    i.alertes += x.alertes;
                    for (s, noms) in &x.services {
                        noms.iter().for_each(|(n, &quand)| i.noter(s, n, quand));
                    }
                }
                premier
            }
        };
        let i = &mut self.incidents[n];
        i.fin = t;
        i.alertes += 1;
        i.noter(service, nom, t);
    }

    // ---- Chercher la cause : des points, et surtout des raisons ----
    fn causes(&self, i: &Incident) -> Vec<Cause> {
        let candidats: BTreeSet<&String> = i.services.keys().chain(i.services.keys().flat_map(|s| &self.sous[s])).collect();
        let total = i.services.len() as i64;
        let mut r: Vec<Cause> = candidats.into_iter().map(|c| {
            let explique = i.services.keys().filter(|s| *s == c || self.sous[*s].contains(c)).count() as i64;
            let (mut pour, mut contre, mut points) = (vec![format!("explique {explique} services sur {total}")], vec![], explique * 100 / total);
            if let Some(noms) = i.services.get(c) {
                pour.push(format!("en alerte : {}", noms.keys().cloned().collect::<Vec<_>>().join(", ")));
                points += 30;
                let retard = noms.values().min().unwrap_or(&i.debut) - i.debut;
                if retard > self.r.retard {
                    contre.push(format!("en alerte {retard} s après le début"));
                    points -= 20;
                }
            } else {
                contre.push("aucune alerte sur ce service".into());
            }
            if let Some(x) = self.changements.iter().rfind(|x| x.service == *c && (i.debut - HEURE..=i.fin).contains(&x.t)) {
                let quand = i.debut - x.t;
                if quand >= 0 {
                    pour.push(format!("changement {quand} s avant : {}", x.quoi));
                    points += 40;
                } else {
                    contre.push(format!("changement {} s après : {}", -quand, x.quoi));
                }
            }
            Cause { service: c.clone(), points, pour, contre }
        }).collect();
        r.sort_by_key(|c| Reverse(c.points)); // Tri stable : à égalité, l'ordre alphabétique des candidats demeure.
        r
    }

    /// Un geste écrit d'avance, pour une cause qui se détache. Sinon, la raison de ne rien proposer.
    fn proposer(&self, i: &Incident, causes: &[Cause]) -> Value {
        let premiere = &causes[0].service;
        if let Some(seconde) = causes.get(1).filter(|s| causes[0].points - s.points < self.r.marge) {
            return json!({"raison": format!("causes trop proches : {premiere}, {}", seconde.service)});
        }
        let sonne = |b: &&Runbook| b.service == *premiere && i.services.get(premiere).is_some_and(|noms| noms.contains_key(&b.alerte));
        match self.runbooks.iter().find(sonne) {
            Some(b) => json!({"outil": b.outil, "cible": b.service, "runbook": b.nom}),
            None => json!({"raison": format!("aucun runbook pour {premiere}")}),
        }
    }

    fn bilan(&self) -> Vec<Value> {
        let incidents: Vec<Value> = self.incidents.iter().enumerate().map(|(n, i)| {
            let causes = self.causes(i);
            let montrees: Vec<Value> = causes.iter().take(self.r.causes).map(|c| json!({"service": c.service, "points": c.points, "pour": c.pour, "contre": c.contre})).collect();
            json!({"incident": n + 1, "debut": i.debut, "fin": i.fin, "ouvert": self.t - i.fin <= self.r.fenetre, "alertes": i.alertes,
                "services": i.services.keys().collect::<Vec<_>>(), "causes": montrees, "action": self.proposer(i, &causes)})
        }).collect();
        vec![json!({"incidents": incidents, "silence": self.silence})]
    }

    // ---- Les événements ----
    fn traiter(&mut self, ligne: &[u8]) -> Result<Vec<Value>, String> {
        let o: Value = serde_json::from_slice(ligne).map_err(|_| "illisible")?;
        let genre = ["mesure", "alerte", "changement", "bilan"].into_iter().find(|g| o.get(g).is_some()).ok_or("genre inconnu")?;
        if genre == "bilan" {
            return Ok(self.bilan());
        }
        let nom = o[genre].as_str().filter(|n| !n.is_empty()).ok_or(format!("champ invalide : {genre}"))?;
        let service = o["service"].as_str().filter(|s| self.services.contains_key(*s)).ok_or("service inconnu")?;
        let t = o["t"].as_i64().filter(|t| *t >= 0).ok_or("champ invalide : t")?;
        if genre == "mesure" && !o["v"].is_number() {
            return Err("champ invalide : v".into());
        }
        if t < self.t {
            return Err("temps en arrière".into());
        }
        self.t = t;
        match genre {
            "mesure" => return Ok(self.mesurer(service, nom, t, &o["v"])),
            "alerte" => self.alerter(service, nom, t),
            _ => self.changements.push(Changement { quoi: nom.into(), service: service.into(), t }),
        }
        Ok(vec![])
    }
}

/// La médiane, et l'écart habituel autour d'elle. Une journée folle ne les déplace presque pas.
fn reperer(passe: Vec<f64>, r: &Reglages) -> Option<Repere> {
    if passe.len() < r.minimum {
        return None;
    }
    let centre = mediane(passe.clone());
    let habituel = mediane(passe.iter().map(|x| (x - centre).abs()).collect());
    Some(Repere { centre, echelle: (1.4826 * habituel).max(r.plancher * centre.abs()).max(0.001) })
}

fn main() -> Result<(), Box<dyn error::Error>> {
    let mut v = Veilleur::nouveau(&serde_json::from_slice(&fs::read(env::var("TOPOLOGIE")?)?)?);
    let mut sortie = io::stdout().lock();
    for (n, ligne) in io::stdin().lock().split(b'\n').enumerate() {
        let ligne = ligne?;
        if ligne.trim_ascii().is_empty() {
            continue;
        }
        for r in v.traiter(&ligne).unwrap_or_else(|e| vec![json!({"erreur": format!("ligne {} : {e}", n + 1)})]) {
            writeln!(sortie, "{r}")?;
        }
        sortie.flush()?;
    }
    Ok(())
}
