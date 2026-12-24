//! Un petit agent instrumenté : chaque réponse connaît sa trace et son coût. La télémétrie aide, elle ne gêne jamais.
use std::collections::{BTreeMap, HashSet};
use std::io::{BufRead, BufReader, Read, Write};
use std::sync::LazyLock;
use std::time::{Duration, Instant, SystemTime, UNIX_EPOCH};
use std::{env, fs, io, process};

use serde_json::{Map, Value, json};

const AGENT: &str = "exploitation";
const INTERNE: u8 = 1;
const CLIENT: u8 = 3;

type Objet = Map<String, Value>;

/// La raison courte d'un échec. Peu de valeurs possibles : elle devient une étiquette de métrique.
struct Echec(String);

impl From<ureq::Error> for Echec {
    fn from(e: ureq::Error) -> Self {
        Echec(match e {
            ureq::Error::StatusCode(code) => code.to_string(),
            ureq::Error::Timeout(_) => "timeout".into(),
            ureq::Error::Json(_) => "reponse".into(),
            _ => "connexion".into(),
        })
    }
}
impl From<serde_json::Error> for Echec {
    fn from(_: serde_json::Error) -> Self {
        Echec("reponse".into())
    }
}
impl From<io::Error> for Echec {
    fn from(e: io::Error) -> Self {
        Echec(if e.kind() == io::ErrorKind::TimedOut { "timeout" } else { "connexion" }.into())
    }
}

struct Reglages {
    llm: String,
    modele: String,
    outils: String,
    fournisseur: String,
    collecteur: String,
    service: String,
    instance: String, // Deux agents du même nom ne mélangent pas leurs compteurs.
    contenu: bool,
    prix: [f64; 3],
    echantillon: f64,
    lent_s: f64,
    tours: u32,
    file_max: usize,
}

fn lire(nom: &str, defaut: &str) -> String {
    env::var(nom).ok().filter(|v| !v.is_empty()).unwrap_or(defaut.into())
}

fn nombre<T: std::str::FromStr>(texte: &str) -> T {
    texte.parse().unwrap_or_else(|_| {
        eprintln!("« {texte} » n'est pas un nombre");
        process::exit(2)
    })
}

static R: LazyLock<Reglages> = LazyLock::new(|| {
    let prix: Vec<f64> = lire("PRIX", "0,0,0").split(',').map(nombre).collect();
    Reglages {
        llm: lire("LLM_BASE_URL", ""),
        modele: lire("LLM_MODEL", "faux-llm-1"),
        outils: lire("OUTILS_URL", ""),
        fournisseur: lire("LLM_PROVIDER", "local"),
        collecteur: lire("OTEL_EXPORTER_OTLP_ENDPOINT", "").trim_end_matches('/').into(),
        service: lire("OTEL_SERVICE_NAME", "agent"),
        instance: hasard(8),
        contenu: lire("OTEL_INSTRUMENTATION_GENAI_CAPTURE_CONTENT", "") == "SPAN_ONLY", // Toute autre valeur : aucun contenu.
        prix: prix.try_into().unwrap_or_default(), // Entrée, cache, sortie, par million de jetons.
        echantillon: nombre(&lire("ECHANTILLON", "1")),
        lent_s: nombre(&lire("LENT_S", "30")),
        tours: nombre(&lire("TOURS", "12")),
        file_max: nombre(&lire("FILE_MAX", "512")),
    }
});

/// Bornes conseillées par OpenTelemetry.
static DUREES: LazyLock<Vec<f64>> = LazyLock::new(|| (0..14).map(|n| 0.01 * 2f64.powi(n)).collect());

static HTTP: LazyLock<ureq::Agent> = LazyLock::new(ureq::Agent::new_with_defaults);

fn poster(adresse: &str, corps: Option<&Value>, delai_s: u64, entetes: &[(&str, &str)]) -> Result<ureq::http::Response<ureq::Body>, Echec> {
    let delai = Some(Duration::from_secs(delai_s));
    let reponse = match corps {
        Some(corps) => {
            let demande = entetes.iter().fold(HTTP.post(adresse), |d, (k, v)| d.header(*k, *v));
            demande.config().timeout_global(delai).build().send_json(corps)?
        }
        None => {
            let demande = entetes.iter().fold(HTTP.get(adresse), |d, (k, v)| d.header(*k, *v));
            demande.config().timeout_global(delai).build().call()?
        }
    };
    Ok(reponse)
}

// ---- Les données, au format OTLP ----

/// Remplace les adresses et les numéros français. Sans bibliothèque d'expressions régulières, on avance octet par octet.
fn masquer(texte: &str) -> String {
    masquer_telephones(&masquer_courriels(texte))
}

fn masquer_courriels(texte: &str) -> String {
    let o = texte.as_bytes();
    let (mut sortie, mut copie, mut i) = (String::new(), 0, 0);
    while i < o.len() {
        if o[i] == b'@' {
            let debut = (copie..i).rev().take_while(|&k| o[k].is_ascii_alphanumeric() || b"._%+-".contains(&o[k])).last();
            // Le domaine : des morceaux séparés par des points, deux au moins.
            let (mut fin, mut morceaux, mut k) = (i, 0, i + 1);
            while k < o.len() {
                let suite = (k..o.len()).take_while(|&n| o[n].is_ascii_alphanumeric() || o[n] == b'-').count();
                if suite == 0 {
                    break;
                }
                (fin, morceaux) = (k + suite, morceaux + 1);
                if o.get(fin) != Some(&b'.') {
                    break;
                }
                k = fin + 1;
            }
            if let (Some(debut), true) = (debut, morceaux >= 2) {
                sortie += &texte[copie..debut];
                sortie += "[courriel]";
                (copie, i) = (fin, fin);
                continue;
            }
        }
        i += 1;
    }
    sortie + &texte[copie..]
}

/// La longueur du numéro qui commence ici, s'il y en a un.
fn telephone(o: &[u8]) -> Option<usize> {
    let mut i = if o.starts_with(b"+33") { 3 + (o.get(3) == Some(&b' ')) as usize } else if o.first() == Some(&b'0') { 1 } else { return None };
    if !matches!(o.get(i), Some(b'1'..=b'9')) {
        return None;
    }
    i += 1;
    for _ in 0..4 {
        i += matches!(o.get(i), Some(b' ' | b'.' | b'-')) as usize;
        if !o.get(i..i + 2)?.iter().all(u8::is_ascii_digit) {
            return None;
        }
        i += 2;
    }
    (!o.get(i).is_some_and(u8::is_ascii_digit)).then_some(i)
}

fn masquer_telephones(texte: &str) -> String {
    let o = texte.as_bytes();
    let (mut sortie, mut copie, mut i) = (String::new(), 0, 0);
    while i < o.len() {
        match telephone(&o[i..]).filter(|_| i == 0 || !o[i - 1].is_ascii_digit()) {
            Some(longueur) => {
                sortie += &texte[copie..i];
                sortie += "[telephone]";
                i += longueur;
                copie = i;
            }
            None => i += 1,
        }
    }
    sortie + &texte[copie..]
}

fn nettoyer(x: &Value) -> Value {
    match x {
        Value::String(s) => masquer(s).into(),
        Value::Array(v) => v.iter().map(nettoyer).collect(),
        Value::Object(o) => Value::Object(o.iter().map(|(k, v)| (k.clone(), nettoyer(v))).collect()),
        autre => autre.clone(),
    }
}

fn valeur(x: &Value) -> Value {
    match x {
        Value::Null => json!({}),
        Value::Bool(b) => json!({"boolValue": b}),
        Value::Number(n) if n.is_f64() => json!({"doubleValue": n}),
        Value::Number(n) => json!({"intValue": n.to_string()}), // Les entiers voyagent en texte : JSON les arrondirait au-delà de 2^53.
        Value::String(s) => json!({"stringValue": s}),
        Value::Array(v) => json!({"arrayValue": {"values": v.iter().map(valeur).collect::<Vec<_>>()}}),
        Value::Object(o) => json!({"kvlistValue": {"values": attributs(o)}}),
    }
}

fn attributs(paires: &Objet) -> Value {
    paires.iter().map(|(k, v)| json!({"key": k, "value": valeur(v)})).collect()
}

/// `json!({...})` rend une valeur ; ici, on sait que c'est un objet.
fn objet(v: Value) -> Objet {
    match v {
        Value::Object(o) => o,
        _ => unreachable!("toujours appelé avec un objet littéral"),
    }
}

fn hasard(octets: usize) -> String {
    let mut b = vec![0; octets];
    fs::File::open("/dev/urandom").and_then(|mut f| f.read_exact(&mut b)).expect("source de hasard du système");
    b.iter().map(|o| format!("{o:02x}")).collect()
}

fn horloge() -> u128 {
    SystemTime::now().duration_since(UNIX_EPOCH).unwrap_or_default().as_nanos()
}

struct Span {
    nom: String,
    genre: u8,
    trace: String,
    id: String,
    parent: String,
    debut: u128,
    chrono: Instant, // L'horloge murale peut reculer, pas celle-ci.
    duree: Duration,
    erreur: Option<String>,
    a: Objet,
}

impl Span {
    fn finir(&mut self, erreur: Option<&str>) -> f64 {
        self.duree = self.chrono.elapsed();
        self.erreur = erreur.map(String::from);
        if let Some(e) = erreur {
            self.a.insert("error.type".into(), e.into());
        }
        self.duree.as_secs_f64()
    }
    fn fin(&self) -> u128 {
        self.debut + self.duree.as_nanos()
    }
    fn traceparent(&self) -> String {
        format!("00-{}-{}-01", self.trace, self.id)
    }
    fn otlp(&self) -> Value {
        let mut o = json!({"traceId": self.trace, "spanId": self.id, "name": self.nom, "kind": self.genre, "startTimeUnixNano": self.debut.to_string(),
            "endTimeUnixNano": self.fin().to_string(), "attributes": attributs(&self.a), "status": {}});
        if !self.parent.is_empty() {
            o["parentSpanId"] = json!(self.parent);
        }
        if self.erreur.is_some() {
            o["status"] = json!({"code": 2});
        }
        o
    }
}

/// Une série de mesures. Le type dit ce qu'elle contient : on ne peut pas ajouter une durée à un compteur de jetons.
enum Mesure {
    Entier(u64),
    Reel(f64),
    Durees { cases: Vec<u64>, somme: f64 },
}

/// Accumule, puis envoie après chaque mission. Un collecteur absent coûte deux secondes au plus, jamais une mission.
struct Telemetrie {
    debut: u128,
    spans: Vec<Value>,
    journaux: Vec<Value>,
    perdus: usize,
    series: BTreeMap<(String, String), (Objet, Mesure)>,
}

impl Telemetrie {
    fn serie(&mut self, nom: &str, etiquettes: &Objet, neuve: Mesure) -> &mut Mesure {
        let cle = (nom.to_string(), Value::Object(etiquettes.clone()).to_string());
        &mut self.series.entry(cle).or_insert_with(|| (etiquettes.clone(), neuve)).1
    }
    fn compter(&mut self, nom: &str, quantite: u64, etiquettes: &Objet) {
        if let Mesure::Entier(total) = self.serie(nom, etiquettes, Mesure::Entier(0)) {
            *total += quantite;
        }
    }
    fn depenser(&mut self, euros: f64, etiquettes: &Objet) {
        if let Mesure::Reel(total) = self.serie("cursus.cout", etiquettes, Mesure::Reel(0.0)) {
            *total += euros;
        }
    }
    fn mesurer(&mut self, nom: &str, secondes: f64, etiquettes: &Objet) {
        if let Mesure::Durees { cases, somme } = self.serie(nom, etiquettes, Mesure::Durees { cases: vec![0; DUREES.len() + 1], somme: 0.0 }) {
            cases[DUREES.partition_point(|&borne| secondes > borne)] += 1; // Une borne appartient à la case de gauche.
            *somme += secondes;
        }
    }
    fn garder(&mut self, spans: &[Span], journal: Value) {
        self.spans.extend(spans.iter().map(Span::otlp));
        self.journaux.push(journal);
        self.journaux.drain(..self.journaux.len().saturating_sub(R.file_max));
        let trop = self.spans.len().saturating_sub(R.file_max); // Mémoire bornée : on perd les plus anciens, et on le dit.
        self.spans.drain(..trop);
        self.perdus += trop;
    }
    fn metriques(&self) -> Value {
        let (debut, maintenant) = (self.debut.to_string(), horloge().to_string());
        let mut sorties: BTreeMap<&str, Value> = BTreeMap::new();
        for ((nom, _), (etiquettes, mesure)) in &self.series {
            let mut point = json!({"startTimeUnixNano": debut, "timeUnixNano": maintenant, "attributes": attributs(etiquettes)});
            let (genre, unite) = match mesure {
                Mesure::Entier(total) => {
                    point["asInt"] = json!(total.to_string());
                    ("sum", "{token}")
                }
                Mesure::Reel(total) => {
                    point["asDouble"] = json!(total);
                    ("sum", "EUR")
                }
                Mesure::Durees { cases, somme } => {
                    point["count"] = json!(cases.iter().sum::<u64>().to_string());
                    point["sum"] = json!(somme);
                    point["bucketCounts"] = cases.iter().map(u64::to_string).collect();
                    point["explicitBounds"] = json!(*DUREES);
                    ("histogram", "s")
                }
            };
            let m = sorties.entry(nom).or_insert_with(|| json!({"name": nom, "unit": unite, genre: {"aggregationTemporality": 2, "dataPoints": []}}));
            if genre == "sum" {
                m["sum"]["isMonotonic"] = json!(true);
            }
            m[genre]["dataPoints"].as_array_mut().expect("créé juste au-dessus").push(point);
        }
        sorties.into_values().collect()
    }
    fn envoyer(&mut self) {
        if R.collecteur.is_empty() {
            return;
        }
        let remettre = |chemin: &str, ressource: &str, portee: &str, nom: &str, contenu: Value| -> Result<(), Echec> {
            let corps = json!({ressource: [{"resource": {"attributes": attributs(&objet(json!({"service.name": R.service, "service.instance.id": R.instance})))},
                portee: [{"scope": {"name": "cursus.agent"}, nom: contenu}]}]});
            poster(&format!("{}/v1/{chemin}", R.collecteur), Some(&corps), 2, &[]).map(|_| ())
        };
        // Un échec arrête la suite : on garde ce qui reste, et on réessaie après la mission suivante.
        let _: Result<(), Echec> = (|| {
            if !self.spans.is_empty() {
                remettre("traces", "resourceSpans", "scopeSpans", "spans", json!(self.spans))?;
                self.spans.clear();
            }
            remettre("metrics", "resourceMetrics", "scopeMetrics", "metrics", self.metriques())?;
            if !self.journaux.is_empty() {
                remettre("logs", "resourceLogs", "scopeLogs", "logRecords", json!(self.journaux))?;
                self.journaux.clear();
            }
            Ok(())
        })();
    }
}

// ---- L'agent, et ses trois sortes de spans ----

/// Ce que le flux a déjà livré. Il survit à une coupure : les jetons payés sont comptés.
#[derive(Default)]
struct Recu {
    contenu: String,
    appels: Vec<Value>,
    fin: Option<String>,
    usage: Option<Value>,
}

struct Mission<'a> {
    t: &'a mut Telemetrie,
    regles: &'a Value,
    tache: String,
    conversation: Option<String>,
    trace: String,
    racine: String,
    spans: Vec<Span>,
    tours: u32,
    entree: u64,
    sortie: u64,
    cout: f64,
}

fn contexte(texte: &str) -> Option<(String, String)> {
    let morceaux: Vec<&str> = texte.split('-').collect();
    let [version, trace, parent, drapeaux] = morceaux[..] else { return None };
    let hexa = |s: &str, n: usize| s.len() == n && s.bytes().all(|c| matches!(c, b'0'..=b'9' | b'a'..=b'f'));
    let utile = |s: &str| s.bytes().any(|c| c != b'0');
    (version == "00" && hexa(trace, 32) && hexa(parent, 16) && hexa(drapeaux, 2) && utile(trace) && utile(parent)).then(|| (trace.into(), parent.into()))
}

fn avec_erreur(etiquettes: &Objet, erreur: Option<&str>) -> Objet {
    let mut copie = etiquettes.clone();
    if let Some(e) = erreur {
        copie.insert("error.type".into(), e.into());
    }
    copie
}

fn ajouter(cible: &mut Value, bout: &Value) {
    if let (Value::String(texte), Some(suite)) = (cible, bout.as_str()) {
        texte.push_str(suite);
    }
}

impl Mission<'_> {
    fn ouvrir(&mut self, nom: String, genre: u8, parent: String, mut a: Objet) -> usize {
        a.insert("gen_ai.agent.name".into(), AGENT.into());
        if let Some(c) = &self.conversation {
            a.insert("gen_ai.conversation.id".into(), c.clone().into());
        }
        self.spans.push(Span { nom, genre, trace: self.trace.clone(), id: hasard(8), parent, debut: horloge(), chrono: Instant::now(), duree: Duration::ZERO, erreur: None, a });
        self.spans.len() - 1
    }

    fn suivre_le_flux(&mut self, n: usize, corps: &Value, commun: &Objet, recu: &mut Recu) -> Result<(), Echec> {
        let traceparent = self.spans[n].traceparent();
        let cle = format!("Bearer {}", lire("LLM_API_KEY", ""));
        let mut entetes = vec![("traceparent", traceparent.as_str())];
        if cle != "Bearer " {
            entetes.push(("Authorization", &cle));
        }
        let mut reponse = poster(&format!("{}/chat/completions", R.llm), Some(corps), 120, &entetes)?;
        let mut premier = None;
        for ligne in BufReader::new(reponse.body_mut().as_reader()).lines() {
            let ligne = ligne?;
            let Some(donnees) = ligne.strip_prefix("data:").map(str::trim).filter(|d| *d != "[DONE]") else { continue };
            let x: Value = serde_json::from_str(donnees)?;
            let span = &mut self.spans[n];
            if premier.is_none() {
                let secondes = span.chrono.elapsed().as_secs_f64();
                span.a.insert("gen_ai.response.time_to_first_chunk".into(), secondes.into());
                self.t.mesurer("gen_ai.client.inference.time_to_first_chunk", secondes, commun);
                premier = Some(secondes);
            }
            span.a.insert("gen_ai.response.id".into(), x["id"].clone());
            span.a.insert("gen_ai.response.model".into(), x["model"].clone());
            if x["usage"].is_object() {
                recu.usage = Some(x["usage"].clone());
            }
            for choix in x["choices"].as_array().into_iter().flatten() {
                if let Some(fin) = choix["finish_reason"].as_str() {
                    recu.fin = Some(fin.into());
                }
                recu.contenu += choix["delta"]["content"].as_str().unwrap_or("");
                for bout in choix["delta"]["tool_calls"].as_array().into_iter().flatten() {
                    let rang = bout["index"].as_u64().unwrap_or(0).min(63) as usize; // Un modèle ne réserve pas notre mémoire.
                    while recu.appels.len() <= rang {
                        recu.appels.push(json!({"id": "", "type": "function", "function": {"name": "", "arguments": ""}}));
                    }
                    let appel = &mut recu.appels[rang];
                    ajouter(&mut appel["id"], &bout["id"]);
                    for champ in ["name", "arguments"] {
                        ajouter(&mut appel["function"][champ], &bout["function"][champ]);
                    }
                }
            }
        }
        match recu.fin.as_deref() {
            Some("stop" | "tool_calls") => Ok(()),
            _ => Err(Echec("reponse".into())),
        }
    }

    fn discuter(&mut self, messages: &[Value], contrats: &[Value]) -> Result<Value, Echec> {
        let commun = objet(json!({"gen_ai.operation.name": "chat", "gen_ai.provider.name": R.fournisseur, "gen_ai.request.model": R.modele}));
        let mut a = commun.clone();
        if let Ok(adresse) = R.llm.parse::<ureq::http::Uri>() {
            let defaut = if adresse.scheme_str() == Some("https") { 443 } else { 80 };
            a.insert("server.address".into(), adresse.host().unwrap_or("").into());
            a.insert("server.port".into(), adresse.port_u16().unwrap_or(defaut).into());
        }
        a.insert("gen_ai.request.stream".into(), true.into());
        let n = self.ouvrir(format!("chat {}", R.modele), CLIENT, self.racine.clone(), a);
        self.tours += 1;
        let corps = json!({"model": R.modele, "messages": messages, "tools": contrats, "temperature": 0, "max_tokens": 700, "stream": true,
            "stream_options": {"include_usage": true}});
        let mut recu = Recu::default();
        let issue = self.suivre_le_flux(n, &corps, &commun, &mut recu);
        // Même en panne, les jetons déjà payés sont comptés.
        if let Some(usage) = &recu.usage {
            let lu = |chemin: &str| usage.pointer(chemin).and_then(Value::as_u64).unwrap_or(0);
            let (entree, sortie, cache) = (lu("/prompt_tokens"), lu("/completion_tokens"), lu("/prompt_tokens_details/cached_tokens"));
            let cout = (entree.saturating_sub(cache) as f64 * R.prix[0] + cache as f64 * R.prix[1] + sortie as f64 * R.prix[2]) / 1e6;
            (self.entree, self.sortie, self.cout) = (self.entree + entree, self.sortie + sortie, self.cout + cout);
            let a = &mut self.spans[n].a;
            a.extend(objet(json!({"gen_ai.usage.input_tokens": entree, "gen_ai.usage.output_tokens": sortie, "cursus.cout": cout})));
            if cache > 0 {
                a.insert("gen_ai.usage.cache_read.input_tokens".into(), cache.into());
            }
            for (nom, quantite) in [("input_tokens", entree), ("cache_read.input_tokens", cache), ("output_tokens", sortie)] {
                self.t.compter(&format!("gen_ai.client.inference.usage.{nom}"), quantite, &commun);
            }
            self.t.depenser(cout, &objet(json!({"gen_ai.agent.name": AGENT, "gen_ai.request.model": R.modele})));
        }
        if let Some(fin) = &recu.fin {
            self.spans[n].a.insert("gen_ai.response.finish_reasons".into(), json!([fin]));
        }
        let erreur = issue.as_ref().err().map(|e| e.0.as_str());
        let duree = self.spans[n].finir(erreur);
        self.t.mesurer("gen_ai.client.inference.duration", duree, &avec_erreur(&commun, erreur));
        issue?;
        let mut message = json!({"role": "assistant", "content": recu.contenu});
        if !recu.appels.is_empty() {
            message["tool_calls"] = json!(recu.appels);
        }
        Ok(message)
    }

    fn agir(&mut self, appel: &Value, connus: &HashSet<String>) -> Result<(String, Option<String>), Echec> {
        let demande = appel["function"]["name"].as_str().unwrap_or("");
        let nom = if connus.contains(demande) { demande } else { "inconnu" }; // Un nom inventé par le modèle ne crée pas une nouvelle série.
        let a = json!({"gen_ai.operation.name": "execute_tool", "gen_ai.tool.name": nom, "gen_ai.tool.type": "function", "gen_ai.tool.call.id": appel["id"]});
        let n = self.ouvrir(format!("execute_tool {nom}"), INTERNE, self.racine.clone(), objet(a));
        let traceparent = self.spans[n].traceparent();
        let arguments = serde_json::from_str::<Value>(appel["function"]["arguments"].as_str().unwrap_or(""));
        if let (true, Ok(arguments)) = (R.contenu, &arguments) {
            self.spans[n].a.insert("gen_ai.tool.call.arguments".into(), nettoyer(arguments));
        }
        let issue: Result<(Value, Option<&str>), Echec> = match arguments {
            Err(_) => Ok((json!({"erreur": "les arguments ne sont pas du JSON"}), Some("arguments"))),
            Ok(_) if nom == "inconnu" => Ok((json!({"erreur": "outil inconnu"}), Some("outil"))),
            Ok(arguments) => poster(&format!("{}/outils/{nom}", R.outils), Some(&arguments), 120, &[("traceparent", &traceparent)])
                .and_then(|mut r| Ok(r.body_mut().read_json::<Value>()?))
                .map(|r| if r.get("erreur").is_some() { (r, Some("outil")) } else { (r, None) }),
        };
        let erreur = match &issue {
            Ok((_, erreur)) => erreur.map(String::from),
            Err(e) => Some(e.0.clone()),
        };
        if let (true, Ok((resultat, _))) = (R.contenu, &issue) {
            self.spans[n].a.insert("gen_ai.tool.call.result".into(), nettoyer(resultat));
        }
        let duree = self.spans[n].finir(erreur.as_deref());
        self.t.mesurer("gen_ai.execute_tool.duration", duree, &avec_erreur(&objet(json!({"gen_ai.tool.name": nom})), erreur.as_deref()));
        issue.map(|(resultat, _)| (resultat.to_string(), erreur))
    }

    fn conduire(&mut self) -> Result<(String, String), Echec> {
        let traceparent = self.spans[0].traceparent();
        let mut contrats: Vec<Value> = poster(&format!("{}/outils", R.outils), None, 120, &[("traceparent", &traceparent)])?.body_mut().read_json()?;
        for c in &mut contrats {
            c.as_object_mut().map(|c| c.remove("effet"));
        }
        let connus = contrats.iter().filter_map(|c| c["function"]["name"].as_str().map(String::from)).collect();
        contrats.push(self.regles["terminer"].clone());
        let mut messages = vec![json!({"role": "system", "content": self.regles["consigne"]}), json!({"role": "user", "content": self.tache})];
        let (mut erreurs, mut muets) = (0, 0);
        while self.tours < R.tours {
            let message = self.discuter(&messages, &contrats)?;
            messages.push(message.clone());
            let Some(appels) = message["tool_calls"].as_array() else {
                muets += 1;
                if muets == 3 {
                    return Ok(("echec".into(), "le modèle ne termine pas la mission".into()));
                }
                messages.push(json!({"role": "user", "content": "Continue avec un outil, ou appelle « terminer »."}));
                continue;
            };
            for appel in appels {
                if appel["function"]["name"] == "terminer" {
                    let fin: Value = serde_json::from_str(appel["function"]["arguments"].as_str().unwrap_or(""))?;
                    return match (fin["issue"].as_str(), fin["compte_rendu"].as_str()) {
                        (Some(issue), Some(texte)) => Ok((issue.into(), texte.into())),
                        _ => Err(Echec("reponse".into())),
                    };
                }
                let (contenu, erreur) = self.agir(appel, &connus)?;
                erreurs = if erreur.is_some() { erreurs + 1 } else { 0 };
                if erreurs == 3 {
                    return Ok(("echec".into(), "3 erreurs d'outil de suite".into()));
                }
                messages.push(json!({"role": "tool", "tool_call_id": appel["id"], "content": contenu}));
            }
        }
        Ok(("budget".into(), format!("{} tours", self.tours)))
    }

    fn clore(&mut self, etat: &str, reponse: &str) {
        let rate = matches!(etat, "echec" | "budget" | "erreur").then_some(etat);
        let mut suite = objet(json!({"cursus.issue": etat, "cursus.tours": self.tours, "cursus.cout": self.cout}));
        let racine = &mut self.spans[0];
        let duree = racine.finir(rate);
        racine.a.extend(suite.clone());
        racine.a.extend(objet(json!({"gen_ai.usage.input_tokens": self.entree, "gen_ai.usage.output_tokens": self.sortie})));
        if R.contenu {
            let parties = |texte: &str| json!([{"type": "text", "content": masquer(texte)}]);
            racine.a.insert("gen_ai.input.messages".into(), json!([{"role": "user", "parts": parties(&self.tache)}]));
            racine.a.insert("gen_ai.output.messages".into(), json!([{"role": "assistant", "parts": parties(reponse), "finish_reason": "stop"}]));
        }
        let etiquettes = objet(json!({"gen_ai.operation.name": "invoke_agent", "gen_ai.agent.name": AGENT}));
        self.t.mesurer("gen_ai.invoke_agent.duration", duree, &avec_erreur(&etiquettes, rate));
        // Le tri se fait à la fin, quand on sait : les échecs et les lenteurs restent toujours, le reste au tirage.
        let tirage = u32::from_str_radix(&self.trace[24..], 16).unwrap_or(0) as f64 / 4294967296.0;
        let gardee = rate.is_some() || duree >= R.lent_s || tirage < R.echantillon;
        suite.insert("cursus.trace_gardee".into(), gardee.into());
        let (niveau, gravite) = if rate.is_some() { (13, "WARN") } else { (9, "INFO") };
        let journal = json!({"timeUnixNano": self.spans[0].fin().to_string(), "severityNumber": niveau, "severityText": gravite, "traceId": self.trace,
            "spanId": self.racine, "body": {"stringValue": "mission terminée"}, "attributes": attributs(&suite)});
        self.t.garder(if gardee { &self.spans } else { &[] }, journal);
    }
}

fn traiter(demande: &Value, regles: &Value, t: &mut Telemetrie) -> Value {
    let (trace, parent) = demande["traceparent"].as_str().and_then(contexte).unwrap_or_else(|| (hasard(16), String::new()));
    let texte = |champ: &str| demande[champ].as_str().map(String::from);
    let mut m = Mission { t, regles, tache: texte("tache").unwrap_or_default(), conversation: texte("conversation"), trace: trace.clone(), racine: String::new(),
        spans: vec![], tours: 0, entree: 0, sortie: 0, cout: 0.0 };
    m.ouvrir(format!("invoke_agent {AGENT}"), INTERNE, parent, objet(json!({"gen_ai.operation.name": "invoke_agent", "gen_ai.request.model": R.modele})));
    m.racine = m.spans[0].id.clone();
    let (etat, reponse) = m.conduire().unwrap_or_else(|e| ("erreur".into(), e.0));
    m.clore(&etat, &reponse);
    json!({"etat": etat, "reponse": reponse, "tours": m.tours, "jetons": m.entree + m.sortie, "cout": (m.cout * 1e6).round() / 1e6, "trace": trace})
}

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let regles: Value = serde_json::from_str(&fs::read_to_string(env::args().nth(1).ok_or("usage : agent consignes.json")?)?)?;
    let mut t = Telemetrie { debut: horloge(), spans: vec![], journaux: vec![], perdus: 0, series: BTreeMap::new() };
    for ligne in io::stdin().lines() {
        println!("{}", traiter(&serde_json::from_str(&ligne?)?, &regles, &mut t));
        io::stdout().flush()?;
        t.envoyer(); // Après la réponse : la personne n'attend pas nos mesures.
    }
    if t.perdus > 0 {
        eprintln!("{}", json!({"spans_perdus": t.perdus}));
    }
    Ok(())
}
