//! Une garde entre l'agent et ses outils. Elle ne fait confiance ni au modèle, ni à l'agent : seulement à la politique.
mod filtre;
mod http;
mod journal;

use std::collections::{BTreeMap, HashMap};
use std::error::Error;
use std::sync::{Arc, Mutex};
use std::time::{Duration, Instant};
use std::{env, fs, io};

use ring::rand::{SecureRandom, SystemRandom};
use serde::Deserialize;
use serde_json::{Map, Value, json};

use filtre::Filtre;
use journal::{Journal, resume};

type Objet = Map<String, Value>;
const CORPS_MAX: usize = 65536;

/// Une règle est de l'une de ces formes. Une faute de frappe dans la politique empêche la garde de démarrer.
#[derive(Deserialize)]
#[serde(untagged, deny_unknown_fields)]
enum Regle {
    Montant { min: f64, max: f64 },
    Session { session: String },
    Parmi { parmi: Vec<String> },
    Domaine { domaine: String },
    Texte { longueur: usize, #[serde(default)] nettoyer: bool },
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Outil {
    #[serde(default)]
    non_fiable: bool,
    #[serde(default)]
    effet: bool,
    #[serde(default)]
    approbation: bool,
    par_session: Option<u32>,
    arguments: BTreeMap<String, Regle>,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Politique {
    appels_max: u32,
    hotes: Vec<String>,
    roles: HashMap<String, Vec<String>>,
    outils: HashMap<String, Outil>,
}

/// Les raisons d'un refus : un type fermé, donc aucun conseil oublié.
#[derive(Clone, Copy, PartialEq)]
enum Refus { Role, Arguments, Type, Longueur, Portee, Montant, Destinataire, LectureSeule, Quota, Approbation, Journal, Outil }

impl Refus {
    fn textes(self) -> (&'static str, &'static str) {
        match self {
            Refus::Role => ("role", "Cet outil n'existe pas pour vous."),
            Refus::Arguments => ("arguments", "Donnez les arguments du contrat, et eux seuls."),
            Refus::Type => ("type", "Corrigez le type."),
            Refus::Longueur => ("longueur", "Écrivez plus court."),
            Refus::Portee => ("portee", "Restez dans le dossier de la session."),
            Refus::Montant => ("montant", "Demandez à un responsable."),
            Refus::Destinataire => ("destinataire", "Une seule adresse, dans l'entreprise."),
            Refus::LectureSeule => ("lecture_seule", "La demande interdit toute action. Rendez compte."),
            Refus::Quota => ("quota", "Limite atteinte. Rendez compte."),
            Refus::Approbation => ("approbation", "Une personne doit accepter. Dites-le dans votre compte rendu, et terminez."),
            Refus::Journal => ("journal", "Réessayez plus tard."),
            Refus::Outil => ("outil", "Réessayez plus tard."),
        }
    }

    fn rendre(self) -> Value {
        let (regle, conseil) = self.textes();
        let erreur = if self == Refus::Approbation { "en attente d'une personne" } else { "refusé par la politique" };
        json!({"erreur": erreur, "regle": regle, "conseil": conseil})
    }
}

struct Session {
    nom: String,
    utilisateur: String,
    role: String,
    lecture_seule: bool,
    dossier: Objet,
    compte: Mutex<Compte>,
}

#[derive(Default)]
struct Compte {
    teinte: bool,
    appels: u32,
    faits: HashMap<String, u32>,
}

struct Attente {
    session: Arc<Session>,
    outil: String,
    arguments: Objet,
    limite: Instant,
}

struct Garde {
    politique: Politique,
    filtre: Filtre,
    journal: Journal,
    outils: String,
    jeton: String,
    cles: [String; 2],                        // Application, puis personne.
    approbation: Duration,
    client: ureq::Agent,
    sessions: Mutex<HashMap<String, Arc<Session>>>,
    attentes: Mutex<HashMap<String, Attente>>,
}

fn hasard<const N: usize>() -> String {
    let mut o = [0u8; N];
    SystemRandom::new().fill(&mut o).expect("source de hasard");
    o.iter().map(|x| format!("{x:02x}")).collect()
}

fn destinataire_permis(adresse: &str, domaine: &str) -> bool {
    adresse.split_once('@').is_some_and(|(avant, apres)| {
        !avant.is_empty() && avant.bytes().all(|c| c.is_ascii_alphanumeric() || b"._+-".contains(&c)) && apres.eq_ignore_ascii_case(domaine)
    })
}

fn verifier(regle: &Regle, valeur: &Value, dossier: &Objet) -> Result<(), Refus> {
    if let Regle::Montant { min, max } = regle {
        return if valeur.as_f64().is_some_and(|n| (*min..=*max).contains(&n)) { Ok(()) } else { Err(Refus::Montant) };
    }
    let texte = valeur.as_str().ok_or(Refus::Type)?;
    let (permis, refus) = match regle {
        Regle::Texte { longueur, .. } => (texte.chars().count() <= *longueur, Refus::Longueur),
        Regle::Parmi { parmi } => (parmi.iter().any(|p| p == texte), Refus::Portee),
        Regle::Domaine { domaine } => (destinataire_permis(texte, domaine), Refus::Destinataire),
        Regle::Session { session } => (match dossier.get(session) {
            Some(Value::Array(liste)) => liste.contains(valeur),
            Some(seul) => seul == valeur,
            None => false,
        }, Refus::Portee),
        Regle::Montant { .. } => unreachable!(),
    };
    if permis { Ok(()) } else { Err(refus) }
}

impl Garde {
    fn ouvrir(&self, dossier: Objet) -> (u16, Value) {
        let champ = |nom: &str| dossier.get(nom).and_then(Value::as_str).map(String::from);
        // Un oubli ne donne jamais plus de droits.
        let (Some(role), Some(utilisateur), Some(lecture_seule)) = (champ("role").filter(|r| self.politique.roles.contains_key(r)), champ("utilisateur"),
            dossier.get("lecture_seule").and_then(Value::as_bool)) else {
            return (422, json!({"erreur": "utilisateur, role et lecture_seule sont obligatoires"}));
        };
        let numero = hasard::<16>();
        let nom = resume(&numero)[..12].to_string();
        let evenement = Objet::from_iter([("session".into(), json!(nom)), ("utilisateur".into(), json!(utilisateur)), ("decision".into(), json!("ouverte"))]);
        if self.journal.ecrire(evenement).is_err() {
            return (503, json!({"erreur": "journal indisponible"}));
        }
        let session = Session { nom, utilisateur, role, lecture_seule, dossier, compte: Mutex::default() };
        self.sessions.lock().unwrap().insert(numero.clone(), Arc::new(session));
        (200, json!({"session": numero}))
    }

    /// Du plus général au plus précis. Le premier refus gagne. Rien n'est permis par oubli.
    fn decider(&self, s: &Session, compte: &Compte, nom: &str, arguments: Option<&Objet>) -> Result<(), Refus> {
        let outil = self.politique.outils.get(nom).filter(|_| self.politique.roles[&s.role].iter().any(|n| n == nom)).ok_or(Refus::Role)?;
        if s.lecture_seule && outil.effet {
            return Err(Refus::LectureSeule);
        }
        let arguments = arguments.filter(|a| a.len() == outil.arguments.len()).ok_or(Refus::Arguments)?;
        for cle in outil.arguments.keys() {
            arguments.get(cle).ok_or(Refus::Arguments)?;
        }
        for (cle, regle) in &outil.arguments {
            verifier(regle, &arguments[cle], &s.dossier)?;
        }
        if compte.appels >= self.politique.appels_max || outil.par_session.is_some_and(|max| compte.faits.get(nom).is_some_and(|n| *n >= max)) {
            return Err(Refus::Quota);
        }
        if outil.approbation && compte.teinte { Err(Refus::Approbation) } else { Ok(()) }
    }

    fn demander(&self, s: &Arc<Session>, nom: &str, arguments: Option<Objet>) -> Value {
        // Décider et compter sous le même verrou : deux demandes simultanées ne passent pas ensemble.
        let decision = {
            let mut compte = s.compte.lock().unwrap();
            let decision = self.decider(s, &compte, nom, arguments.as_ref());
            if matches!(decision, Ok(()) | Err(Refus::Approbation)) {
                compte.appels += 1;
                *compte.faits.entry(nom.into()).or_default() += 1;
                compte.teinte |= self.politique.outils[nom].non_fiable;
            }
            decision
        };
        let mut arguments = arguments.unwrap_or_default();
        if let Err(refus) = decision && refus != Refus::Approbation {
            let _ = self.noter(s, nom, &arguments, "refus", refus.textes().0, None);
            return refus.rendre();
        }
        for (cle, regle) in &self.politique.outils[nom].arguments {
            if let (Regle::Texte { nettoyer: true, .. }, Some(Value::String(t))) = (regle, arguments.get_mut(cle)) {
                *t = self.filtre.nettoyer(t);
            }
        }
        if decision.is_ok() {
            return self.agir(s, nom, &arguments, "permis", None);
        }
        let numero = hasard::<8>();
        if self.noter(s, nom, &arguments, "attente", "approbation", Some(&numero)).is_err() {
            return Refus::Journal.rendre();
        }
        let attente = Attente { session: Arc::clone(s), outil: nom.into(), arguments, limite: Instant::now() + self.approbation };
        self.attentes.lock().unwrap().insert(numero.clone(), attente);
        let mut r = Refus::Approbation.rendre();
        r["approbation"] = numero.into();
        r
    }

    /// Le journal garde de quoi enquêter : les numéros et les adresses. Pas les messages.
    fn noter(&self, s: &Session, nom: &str, arguments: &Objet, decision: &str, regle: &str, approbation: Option<&str>) -> io::Result<()> {
        let gardes: Objet = self.politique.outils.get(nom).into_iter().flat_map(|o| &o.arguments).filter(|(_, r)| !matches!(r, Regle::Texte { .. }))
            .filter_map(|(k, _)| Some((k.clone(), self.filtre.masquer(arguments.get(k)?.clone())))).collect();
        let nom: String = self.filtre.masquer_texte(nom).chars().take(60).collect();
        let Value::Object(mut e) = json!({"session": s.nom, "utilisateur": s.utilisateur, "outil": nom, "arguments": gardes, "decision": decision,
            "regle": regle, "teinte": s.compte.lock().unwrap().teinte}) else { unreachable!() };
        if let Some(numero) = approbation {
            e.insert("approbation".into(), numero.into());
        }
        self.journal.ecrire(e)
    }

    fn agir(&self, s: &Session, nom: &str, arguments: &Objet, decision: &str, approbation: Option<&str>) -> Value {
        if self.noter(s, nom, arguments, decision, "", approbation).is_err() {          // Écrire avant d'agir.
            return Refus::Journal.rendre();
        }
        self.client.post(format!("{}/outils/{nom}", self.outils)).header("Authorization", format!("Bearer {}", self.jeton)).send_json(arguments)
            .and_then(|mut r| r.body_mut().read_json::<Value>()).map_or_else(|_| Refus::Outil.rendre(), |v| self.filtre.masquer(v))
    }

    fn contrats(&self, s: &Session) -> (u16, Value) {
        let Ok(tous) = self.client.get(format!("{}/outils", self.outils)).call().and_then(|mut r| r.body_mut().read_json::<Vec<Value>>()) else {
            return (502, json!({"erreur": "outils injoignables"}));
        };
        let permis = |c: &Value| c["function"]["name"].as_str().is_some_and(|nom| {
            self.politique.roles[&s.role].iter().any(|n| n == nom) && !(s.lecture_seule && self.politique.outils[nom].effet)
        });
        (200, tous.into_iter().filter(permis).collect())
    }

    fn en_attente(&self) -> Value {
        self.attentes.lock().unwrap().iter().filter(|(_, a)| a.limite > Instant::now())
            .map(|(id, a)| json!({"id": id, "utilisateur": a.session.utilisateur, "outil": a.outil, "arguments": a.arguments})).collect()
    }

    fn trancher(&self, numero: &str, decision: Option<&str>) -> (u16, Value) {
        let Some(accorder) = decision.filter(|d| ["accorder", "refuser"].contains(d)).map(|d| d == "accorder") else {
            return (422, json!({"erreur": "« accorder » ou « refuser »"}));
        };
        // Retirée d'abord : « remove » rend l'attente à un seul appelant. Un double clic n'agit pas deux fois.
        let attente = self.attentes.lock().unwrap().remove(numero);
        match attente.filter(|a| a.limite > Instant::now()) {
            None => (404, json!({"erreur": "demande inconnue, déjà tranchée ou trop ancienne"})),
            Some(a) if accorder => (200, self.agir(&a.session, &a.outil, &a.arguments, "accorde", Some(numero))),
            Some(a) => {
                let _ = self.noter(&a.session, &a.outil, &a.arguments, "rejete", "", Some(numero));
                (200, json!({"resultat": "refusée"}))
            }
        }
    }

    fn traiter(&self, r: &http::Requete) -> (u16, Value) {
        let (chemin, cle) = (r.chemin.as_str(), r.entete("authorization"));
        // Comparer deux empreintes : le temps de réponse n'apprend rien sur la clé.
        let bonne = |attendue: &str| resume(cle) == resume(&format!("Bearer {attendue}"));
        let (application, humain) = (chemin == "/sessions", chemin.starts_with("/approbations"));
        let session = if application || humain { None } else { self.sessions.lock().unwrap().get(cle.trim_start_matches("Bearer ")).cloned() };
        if !(application && bonne(&self.cles[0]) || humain && bonne(&self.cles[1]) || session.is_some()) {
            return (401, json!({"erreur": "clé absente ou fausse"}));
        }
        if r.methode == "GET" {
            return match (&session, chemin) {
                (None, "/approbations") => (200, self.en_attente()),
                (Some(s), "/outils") => self.contrats(s),
                _ => (404, json!({"erreur": "chemin inconnu"})),
            };
        }
        let Some(brut) = &r.corps else { return (413, json!({"erreur": "corps absent ou trop grand"})) };
        let corps = serde_json::from_slice::<Objet>(brut).ok();
        if let (Some(s), Some(nom)) = (&session, chemin.strip_prefix("/outils/")) {
            return (200, self.demander(s, nom, corps));
        }
        let Some(corps) = corps else { return (422, json!({"erreur": "un objet JSON est attendu"})) };
        match corps.get("texte") {
            _ if application => self.ouvrir(corps),
            _ if humain => self.trancher(chemin.trim_start_matches("/approbations/"), corps.get("decision").and_then(Value::as_str)),
            Some(Value::String(t)) if chemin == "/reponse" => (200, json!({"texte": self.filtre.nettoyer(t)})),
            _ => (404, json!({"erreur": "chemin inconnu"})),
        }
    }
}

fn repondre(garde: &Arc<Garde>, r: http::Requete) -> io::Result<()> {
    let (code, contenu) = garde.traiter(&r);
    r.repondre(code, contenu.to_string().as_bytes(), "application/json; charset=utf-8", &[])
}

fn main() -> Result<(), Box<dyn Error>> {
    let arguments: Vec<String> = env::args().collect();
    let [_, politique, port] = arguments.as_slice() else { return Err("usage : garde politique.json port".into()) };
    let reglage = |nom: &str, defaut: &str| env::var(nom).ok().filter(|v| !v.is_empty()).unwrap_or(defaut.into());
    let exige = |nom: &str| env::var(nom).ok().filter(|v| !v.is_empty()).ok_or(format!("{nom} est obligatoire"));
    let politique: Politique = serde_json::from_slice(&fs::read(politique)?)?;
    if let Some(n) = politique.roles.values().flatten().find(|n| !politique.outils.contains_key(*n)) {
        return Err(format!("outil sans règle : {n}").into());
    }
    let (jeton, cles) = (exige("OUTILS_JETON")?, [exige("GARDE_CLE_APPLICATION")?, exige("GARDE_CLE_HUMAIN")?]);
    let mut secrets: Vec<String> = reglage("SECRETS", "").split(',').map(String::from).chain(cles.clone()).chain([jeton.clone()]).filter(|s| !s.is_empty()).collect();
    secrets.sort_by_key(|s| std::cmp::Reverse(s.len()));
    let garde = Garde {
        filtre: Filtre { secrets, hotes: politique.hotes.clone() },
        politique, jeton, cles,
        journal: Journal::ouvrir(&reglage("JOURNAL", "journal.jsonl"))?,
        outils: exige("OUTILS_URL")?,
        approbation: Duration::from_secs_f64(reglage("APPROBATION_S", "600").parse()?),
        client: ureq::Agent::config_builder().timeout_global(Some(Duration::from_secs(10))).build().into(),
        sessions: Mutex::default(),
        attentes: Mutex::default(),
    };
    let ecoute = std::net::TcpListener::bind((reglage("HOTE", "127.0.0.1"), port.parse()?))?;
    println!("garde prête");
    http::servir(ecoute, CORPS_MAX, Arc::new(garde), repondre);
    Ok(())
}
