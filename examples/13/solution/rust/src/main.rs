//! Un agent borné, sans framework : une machine à états, un journal, et une fin que le programme vérifie.
use serde_json::{Value, json};
use std::collections::{BTreeSet, HashMap, HashSet};
use std::time::{Duration, Instant};
use std::{env, fs, io, process};

const REPETITIONS: u32 = 3;
const ERREURS: u32 = 3;
const REFUS: u32 = 2;

/// La mission s'arrête : l'état (budget, boucle, echec, erreur) et la raison.
struct Arret(&'static str, String);
type Resultat<T> = Result<T, Arret>;

/// Toute panne technique devient un arrêt « erreur » : l'opérateur « ? » s'en charge.
impl<E: std::error::Error> From<E> for Arret {
    fn from(e: E) -> Self {
        Arret("erreur", e.to_string())
    }
}

fn variable(nom: &str) -> String {
    env::var(nom).unwrap_or_default()
}

fn envoyer(adresse: &str, corps: Option<&Value>) -> Result<Value, ureq::Error> {
    let delai = Some(Duration::from_secs(120));
    let cle = variable("LLM_API_KEY");
    let mut recue = match corps {
        None => ureq::get(adresse).config().timeout_global(delai).build().call()?,
        Some(corps) => {
            let mut requete = ureq::post(adresse).config().timeout_global(delai).build();
            if !cle.is_empty() && adresse.starts_with(&variable("LLM_BASE_URL")) {
                requete = requete.header("Authorization", format!("Bearer {cle}"));
            }
            requete.send_json(corps)?
        }
    };
    recue.body_mut().read_json()
}

struct Mission<'a> {
    regles: &'a Value,
    tache: String,
    mode: String,
    budget: [u64; 3], // tours, jetons, secondes
    debut: Instant,
    tours: u64,
    jetons: u64,
    plan: Value,
    journal: Vec<Value>,
    messages: Vec<Value>,
    contrats: Vec<Value>,
    effets: HashSet<String>,
    vus: HashMap<(String, String, String, u32), u32>,
    changements: u32, // Réparations réussies depuis le début.
    a_verifier: BTreeSet<String>, // Services touchés, pas encore relus en marche. Trié par nature.
}

impl<'a> Mission<'a> {
    fn new(regles: &'a Value, demande: &Value) -> Self {
        let limite = |nom: &str, defaut| demande["budget"][nom].as_u64().unwrap_or(defaut);
        let tache = demande["tache"].as_str().unwrap_or("").to_string();
        Mission {
            regles,
            mode: demande["mode"].as_str().unwrap_or("react").into(),
            budget: [limite("tours", 12), limite("jetons", 40_000), limite("secondes", 120)],
            debut: Instant::now(),
            tours: 0,
            jetons: 0,
            plan: json!([]),
            journal: vec![],
            messages: vec![json!({"role": "system", "content": regles["consigne"]}), json!({"role": "user", "content": tache})],
            tache,
            contrats: vec![],
            effets: HashSet::new(),
            vus: HashMap::new(),
            changements: 0,
            a_verifier: BTreeSet::new(),
        }
    }

    fn noter(&mut self, mut ligne: Value) {
        ligne["tour"] = self.tours.into();
        self.journal.push(ligne);
    }

    // ---- Le modèle, et le budget contrôlé avant chaque appel ----

    fn appeler(&mut self, messages: &[Value], options: (&str, Value)) -> Resultat<Value> {
        let [tours, jetons, secondes] = self.budget;
        if self.tours >= tours {
            return Err(Arret("budget", format!("{} tours", self.tours)));
        }
        if self.jetons >= jetons {
            return Err(Arret("budget", format!("{} jetons", self.jetons)));
        }
        if self.debut.elapsed().as_secs() >= secondes {
            return Err(Arret("budget", "durée dépassée".into()));
        }
        self.tours += 1;
        let modele = Some(variable("LLM_MODEL")).filter(|m| !m.is_empty()).unwrap_or("faux-llm-1".into());
        let mut corps = json!({"model": modele, "messages": messages, "temperature": 0, "max_tokens": 700});
        corps[options.0] = options.1;
        let mut reponse = envoyer(&format!("{}/chat/completions", variable("LLM_BASE_URL")), Some(&corps))?;
        self.jetons += reponse["usage"]["total_tokens"].as_u64().unwrap_or(0);
        let choix = &mut reponse["choices"][0];
        match choix["finish_reason"].as_str() {
            Some("stop" | "tool_calls") => Ok(choix["message"].take()),
            autre => Err(Arret("erreur", format!("réponse incomplète ({autre:?})"))),
        }
    }

    fn structurer(&mut self, consigne: &str, texte: String, schema: &str) -> Resultat<Value> {
        let messages = [json!({"role": "system", "content": self.regles[consigne]}), json!({"role": "user", "content": texte})];
        let format = json!({"type": "json_schema", "json_schema": {"name": "reponse", "strict": true, "schema": self.regles[schema]}});
        let message = self.appeler(&messages, ("response_format", format))?;
        Ok(serde_json::from_str(message["content"].as_str().unwrap_or(""))?)
    }

    // ---- Les états ----

    fn planifier(&mut self) -> Resultat<()> {
        let ligne = |c: &Value| format!("- {} : {}\n", texte(&c["function"]["name"]), texte(&c["function"]["description"]));
        let outils: String = self.contrats.iter().map(ligne).collect();
        let demande = format!("Outils :\n{outils}\nMission : {}", self.tache);
        self.plan = self.structurer("plan", demande, "schema_plan")?["etapes"].take();
        let etapes = self.plan.as_array().ok_or(Arret("erreur", "plan illisible".into()))?;
        let nombre = etapes.len();
        let liste: String = etapes.iter().enumerate().map(|(i, e)| format!("\n{}. {}", i + 1, texte(e))).collect();
        self.messages[1]["content"] = format!("{}\n\nPlan proposé, à adapter selon ce que tu constates :{liste}", self.tache).into();
        self.noter(json!({"etat": "planifier", "etapes": nombre}));
        Ok(())
    }

    fn agir(&mut self, appel: &Value) -> Resultat<(String, bool)> {
        let (nom, brut) = (texte(&appel["function"]["name"]), texte(&appel["function"]["arguments"]));
        let lus: Option<Value> = serde_json::from_str(&brut).ok();
        let connu = self.contrats.iter().any(|c| c["function"]["name"] == nom);
        let resultat = match &lus {
            _ if !connu => json!({"erreur": "outil inconnu", "conseil": "Utilisez un outil de la liste."}),
            None => json!({"erreur": "les arguments ne sont pas du JSON", "conseil": "Envoyez un objet.", "invalide": true}),
            Some(lus) => envoyer(&format!("{}/outils/{nom}", variable("OUTILS_URL")), Some(lus))?,
        };
        let reussi = resultat.get("erreur").is_none();
        let arguments = lus.unwrap_or(json!({}));
        let service = texte(&arguments["service"]);
        self.noter(json!({"etat": "agir", "outil": nom, "arguments": arguments, "statut": if reussi { "ok" } else { "erreur" }}));
        let effet = self.effets.contains(&nom);
        if effet {
            if resultat["invalide"] != true {
                self.a_verifier.insert(service); // Un appel refusé n'a rien touché.
            }
            self.changements += u32::from(reussi);
        } else if nom == "lire_etat" && resultat["resultat"]["etat"] == "en marche" {
            self.a_verifier.remove(&service);
        }
        let contenu = resultat.to_string();
        // Une lecture refaite après une réparation n'est pas une répétition : le monde a changé.
        let moment = if effet { 0 } else { self.changements };
        let fois = self.vus.entry((nom.clone(), brut, contenu.clone(), moment)).or_insert(0);
        *fois += 1;
        if *fois == REPETITIONS {
            return Err(Arret("boucle", format!("{nom} répété {REPETITIONS} fois, avec le même résultat")));
        }
        Ok((contenu, reussi))
    }

    /// Le modèle dit avoir fini. Ce contrôle ne lui demande pas son avis : il relit le journal.
    fn verifier(&self, fin: &Value) -> Option<String> {
        if !matches!(fin["issue"].as_str(), Some("resolu" | "impossible" | "information")) || texte(&fin["compte_rendu"]).is_empty() {
            return Some("issue ou compte_rendu manquant".into());
        }
        if fin["issue"] != "resolu" || self.a_verifier.is_empty() {
            return None;
        }
        let noms = self.a_verifier.iter().cloned().collect::<Vec<_>>().join(", ");
        Some(format!("rien ne prouve que {noms} fonctionne : appelle lire_etat, puis répare ou termine avec « impossible »"))
    }

    fn critiquer(&mut self, fin: &Value) -> Resultat<Option<String>> {
        let lignes: String = self.journal.iter().map(|l| format!("{l}\n")).collect();
        let demande = format!("Demande : {}\n\nJournal :\n{lignes}\nCompte rendu : {fin}", self.tache);
        let avis = self.structurer("critique", demande, "schema_critique")?;
        let accepte = avis["accepte"] == true;
        self.noter(json!({"etat": "critiquer", "statut": if accepte { "accepte" } else { "refuse" }}));
        let manque = Some(texte(&avis["manque"])).filter(|m| !m.is_empty()).unwrap_or("travail refusé par la relecture".into());
        Ok((!accepte).then_some(manque))
    }

    // ---- La boucle ----

    fn preparer(&mut self) -> Resultat<()> {
        let recus = envoyer(&format!("{}/outils", variable("OUTILS_URL")), None)?;
        for mut contrat in recus.as_array().cloned().unwrap_or_default() {
            let effet = contrat.as_object_mut().and_then(|c| c.remove("effet"));
            if effet == Some(true.into()) {
                self.effets.insert(texte(&contrat["function"]["name"]));
            }
            self.contrats.push(contrat);
        }
        Ok(())
    }

    fn conduire(&mut self) -> Resultat<Value> {
        self.preparer()?;
        if self.mode == "plan" {
            self.planifier()?;
        }
        let outils: Value = self.contrats.iter().chain([&self.regles["terminer"]]).cloned().collect();
        let (mut refus, mut critiques, mut erreurs) = (0, 0, 0);
        loop {
            let messages = self.messages.clone();
            let message = self.appeler(&messages, ("tools", outils.clone()))?;
            let appels = message["tool_calls"].as_array().cloned().unwrap_or_default();
            self.messages.push(message);
            if appels.is_empty() {
                self.refuser(&mut refus, "aucun outil appelé")?; // Du texte sans outil : ce n'est pas une fin.
                self.messages.push(json!({"role": "user", "content": "Continue avec un outil, ou appelle « terminer »."}));
            }
            for appel in &appels {
                let contenu = if appel["function"]["name"] != "terminer" {
                    let (contenu, reussi) = self.agir(appel)?;
                    erreurs = if reussi { 0 } else { erreurs + 1 };
                    if erreurs == ERREURS {
                        return Err(Arret("echec", format!("{ERREURS} erreurs d'outil de suite")));
                    }
                    contenu
                } else {
                    let fin: Value = serde_json::from_str(&texte(&appel["function"]["arguments"])).unwrap_or_default();
                    let mut manque = self.verifier(&fin);
                    if manque.is_none() && self.mode == "critique" && critiques == 0 {
                        critiques += 1;
                        manque = self.critiquer(&fin)?;
                    }
                    let Some(manque) = manque else {
                        self.noter(json!({"etat": "terminer", "statut": fin["issue"]}));
                        return Ok(fin);
                    };
                    self.refuser(&mut refus, &manque)?;
                    json!({"erreur": "mission non terminée", "conseil": manque}).to_string()
                };
                self.messages.push(json!({"role": "tool", "tool_call_id": appel["id"], "content": contenu}));
            }
        }
    }

    fn refuser(&mut self, refus: &mut u32, raison: &str) -> Resultat<()> {
        self.noter(json!({"etat": "refuser", "raison": raison}));
        *refus += 1;
        if *refus > REFUS { Err(Arret("echec", format!("fin refusée : {raison}"))) } else { Ok(()) }
    }
}

fn texte(valeur: &Value) -> String {
    valeur.as_str().unwrap_or("").to_string()
}

fn main() {
    let regles = env::args().nth(1).and_then(|c| fs::read_to_string(c).ok()).and_then(|t| serde_json::from_str::<Value>(&t).ok());
    let Some(regles) = regles else {
        eprintln!("erreur : règles illisibles");
        process::exit(2);
    };
    for ligne in io::stdin().lines().map_while(Result::ok) {
        let demande: Value = serde_json::from_str(&ligne).unwrap_or_default();
        let mut m = Mission::new(&regles, &demande);
        let (etat, reponse) = match m.conduire() {
            Ok(fin) => (texte(&fin["issue"]), texte(&fin["compte_rendu"])),
            Err(Arret(etat, raison)) => (etat.to_string(), raison),
        };
        println!("{}", json!({"etat": etat, "reponse": reponse, "tours": m.tours, "jetons": m.jetons, "plan": m.plan, "journal": m.journal}));
    }
}
