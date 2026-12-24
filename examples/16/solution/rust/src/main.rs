//! Serveur MCP, révision 2026-07-28. Sans argument : entrée et sortie standard. « http PORT » : Streamable HTTP.
use ring::hmac;
use ring::rand::{SecureRandom, SystemRandom};
use serde_json::{Map, Value, json};
use std::collections::BTreeMap;
use std::io::{self, BufRead, BufReader, Read, Write};
use std::net::{TcpListener, TcpStream};
use std::path::PathBuf;
use std::sync::Mutex;
use std::time::{Duration, Instant, SystemTime, UNIX_EPOCH};
use std::{env, fs, thread};

const VERSION: &str = "2026-07-28";
const CLE_VERSION: &str = "io.modelcontextprotocol/protocolVersion";
const CLE_CLIENT: &str = "io.modelcontextprotocol/clientCapabilities";
const CLE_SERVEUR: &str = "io.modelcontextprotocol/serverInfo";
const DESCRIPTION: &str = "/.well-known/oauth-protected-resource/mcp";
const OCTETS_MAX: usize = 1 << 20;
const FIN_JOURNAL: usize = 4000;
static VERROU: Mutex<()> = Mutex::new(());

/// Tout ce qui peut empêcher une réponse. Le type oblige à traiter chaque cas.
enum Echec {
    Protocole(i64, String, Option<Value>),
    Droit(&'static str),
    Interne(String),
}

impl<E: std::error::Error> From<E> for Echec {
    fn from(e: E) -> Self {
        Echec::Interne(e.to_string())
    }
}

type Resultat = Result<Value, Echec>;

fn protocole<T>(code: i64, message: &str, data: Option<Value>) -> Result<T, Echec> {
    Err(Echec::Protocole(code, message.into(), data))
}

struct Identite {
    nom: String,
    droits: Vec<String>,
}

fn mots(texte: &str) -> Vec<String> {
    texte.split_whitespace().map(String::from).collect()
}

fn reglage(nom: &str) -> String {
    env::var(nom).unwrap_or_default()
}

fn maintenant() -> f64 {
    SystemTime::now().duration_since(UNIX_EPOCH).unwrap_or_default().as_secs_f64()
}

// ---- Jetons signés : la même fonction sert au jeton d'accès et à l'état confié au client ----

const URL: &[u8; 64] = b"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_";

fn b64(octets: &[u8]) -> String {
    let mut sortie = String::new();
    for bloc in octets.chunks(3) {
        let n = bloc.iter().fold(0u32, |n, o| n << 8 | u32::from(*o)) << (8 * (3 - bloc.len()));
        for i in 0..=bloc.len() {
            sortie.push(URL[(n >> (18 - 6 * i) & 63) as usize] as char);
        }
    }
    sortie
}

/// Accepte les deux alphabets, avec ou sans remplissage : l'en-tête Mcp-Name emploie l'autre.
fn deb64(texte: &str) -> Option<Vec<u8>> {
    let texte = texte.trim_end_matches('=');
    if texte.len() % 4 == 1 {
        return None;
    }
    let (mut n, mut bits, mut sortie) = (0u32, 0, Vec::new());
    for o in texte.bytes() {
        let o = match o { b'+' => b'-', b'/' => b'_', autre => autre };
        n = n << 6 | URL.iter().position(|x| *x == o)? as u32;
        bits += 6;
        if bits >= 8 {
            bits -= 8;
            sortie.push((n >> bits) as u8);
            n &= (1 << bits) - 1;
        }
    }
    Some(sortie)
}

fn signer(charge: &Value, cle: &str) -> String {
    let texte = format!("{}.{}", b64(br#"{"alg":"HS256","typ":"JWT"}"#), b64(charge.to_string().as_bytes()));
    let signature = hmac::sign(&hmac::Key::new(hmac::HMAC_SHA256, cle.as_bytes()), texte.as_bytes());
    format!("{texte}.{}", b64(signature.as_ref()))
}

/// Rend la charge, ou None. L'algorithme est imposé ici : celui que propose le jeton ne nous engage pas.
fn ouvrir(jeton: &str, cle: &str) -> Option<Value> {
    let (texte, signe) = jeton.rsplit_once('.')?;
    let (entete, charge) = texte.split_once('.')?;
    let entete: Value = serde_json::from_slice(&deb64(entete)?).ok()?;
    if entete["alg"] != "HS256" {
        return None;
    }
    hmac::verify(&hmac::Key::new(hmac::HMAC_SHA256, cle.as_bytes()), texte.as_bytes(), &deb64(signe)?).ok()?;
    let charge: Value = serde_json::from_slice(&deb64(charge)?).ok()?;
    (charge["exp"].as_f64()? > maintenant()).then_some(charge)
}

// ---- Le métier ----

fn donnees(nom: &str) -> PathBuf {
    PathBuf::from(reglage("DONNEES")).join(nom)
}

/// Le numéro rend l'action unique, même si la demande est rejouée.
fn redemarrer(service: &str, qui: &str, numero: &str) -> Result<String, Echec> {
    let _garde = VERROU.lock().unwrap_or_else(|e| e.into_inner());
    let mut f = fs::OpenOptions::new().read(true).append(true).create(true).open(donnees("actions.jsonl"))?;
    for ligne in BufReader::new(&f).lines() {
        if serde_json::from_str::<Value>(&ligne?)?["numero"] == numero {
            return Ok(format!("{service} : redémarrage déjà fait"));
        }
    }
    writeln!(f, "{}", json!({"service": service, "qui": qui, "numero": numero}))?;
    Ok(format!("{service} : redémarrage demandé"))
}

fn droit(outil: &str) -> Option<&'static str> {
    match outil {
        "etat_service" => Some("lire"),
        "redemarrer_service" => Some("agir"),
        _ => None,
    }
}

fn outils() -> [Value; 2] {
    let schema = json!({"type": "object", "required": ["service"], "additionalProperties": false,
        "properties": {"service": {"type": "string", "description": "Nom du service, par exemple atlas"}}});
    [json!({"name": "etat_service", "title": "État d'un service", "description": "Donne l'état d'un service. Ne change rien.",
        "inputSchema": schema, "annotations": {"readOnlyHint": true}}),
     json!({"name": "redemarrer_service", "title": "Redémarrer un service", "description": "Redémarre un service, après l'accord d'une personne.",
        "inputSchema": schema, "annotations": {"readOnlyHint": false, "destructiveHint": true}})]
}

fn texte(message: String, erreur: bool) -> Resultat {
    Ok(json!({"content": [{"type": "text", "text": message}], "isError": erreur}))
}

fn appeler(params: &Value, client: &Map<String, Value>, qui: &Identite) -> Resultat {
    let nom = params["name"].as_str().unwrap_or_default();
    let Some(droit) = droit(nom) else { return protocole(-32602, "outil inconnu", None) };
    if !qui.droits.iter().any(|d| d == droit) {
        return Err(Echec::Droit(droit));
    }
    let connus: BTreeMap<String, String> = serde_json::from_slice(&fs::read(donnees("services.json"))?)?;
    let service = params["arguments"].as_object().filter(|a| a.len() == 1).and_then(|a| a.get("service")?.as_str()).unwrap_or_default();
    let Some(etat) = connus.get(service) else {                                          // Le modèle peut se corriger.
        return texte(format!("Service inconnu. Services : {}", connus.into_keys().collect::<Vec<_>>().join(", ")), true);
    };
    if nom == "etat_service" {
        return texte(format!("{service} : {etat}"), false);
    }
    let Some(retour) = params.get("requestState") else {                                 // Premier passage : demander.
        if !client.contains_key("elicitation") {
            return protocole(-32021, "ce client ne sait pas interroger une personne", Some(json!({"requiredCapabilities": {"elicitation": {}}})));
        }
        let mut hasard = [0u8; 8];
        SystemRandom::new().fill(&mut hasard).map_err(|_| Echec::Interne("pas de hasard".into()))?;
        let numero: String = hasard.iter().map(|o| format!("{o:02x}")).collect();
        let duree: f64 = reglage("DUREE_ETAT").parse().unwrap_or(300.0);
        let etat = json!({"qui": qui.nom, "service": service, "numero": numero, "exp": maintenant() + duree});
        return Ok(json!({"resultType": "input_required", "requestState": signer(&etat, &reglage("SECRET_ETAT")), "inputRequests": {"accord": {
            "method": "elicitation/create", "params": {"mode": "form", "message": format!("Redémarrer {service} ?"), "requestedSchema": {
                "type": "object", "properties": {"confirmer": {"type": "boolean", "title": "Je confirme"}}, "required": ["confirmer"]}}}}}));
    };
    let etat = retour.as_str().and_then(|r| ouvrir(r, &reglage("SECRET_ETAT")));          // Second passage : l'état revient du client.
    let Some(etat) = etat.filter(|e| e["qui"] == qui.nom.as_str() && e["service"] == service) else {
        return protocole(-32602, "état refusé : falsifié, périmé, ou émis pour une autre demande", None);
    };
    let accord = &params["inputResponses"]["accord"];
    if accord["action"] != "accept" || accord["content"]["confirmer"] != true {
        return texte(format!("{service} : annulé, la personne n'a pas confirmé"), false);
    }
    texte(redemarrer(service, &qui.nom, etat["numero"].as_str().unwrap_or_default())?, false)
}

fn journaux() -> Result<Vec<String>, Echec> {
    let mut noms = Vec::new();
    for entree in fs::read_dir(donnees("journaux"))? {
        let entree = entree?;                                                             // file_type ne suit pas les liens symboliques.
        if let Ok(nom) = entree.file_name().into_string() && nom.ends_with(".log") && entree.file_type()?.is_file() {
            noms.push(nom);
        }
    }
    noms.sort();
    Ok(noms)
}

fn lire(uri: &Value) -> Resultat {
    // On cherche dans une liste : aucun chemin n'est construit avec l'URI.
    let Some(nom) = journaux()?.into_iter().find(|n| *uri == format!("journal:///{n}")) else {
        return protocole(-32602, "ressource inconnue", Some(json!({"uri": uri})));
    };
    let mut octets = fs::read(donnees("journaux").join(nom))?;
    if octets.len() > FIN_JOURNAL {
        octets.drain(..octets.len() - FIN_JOURNAL);
        let ligne = octets.iter().position(|o| *o == b'\n').map_or(0, |i| i + 1);
        octets.drain(..ligne);
    }
    Ok(json!({"contents": [{"uri": uri, "mimeType": "text/plain", "text": String::from_utf8_lossy(&octets)}]}))
}

// ---- Le protocole : une demande entre, une réponse sort, rien n'est retenu entre les deux ----

fn cache(mut resultat: Value, portee: &str) -> Resultat {
    resultat["ttlMs"] = json!(60000);
    resultat["cacheScope"] = json!(portee);
    Ok(resultat)
}

fn repondre(methode: &str, params: &Value, client: &Map<String, Value>, qui: &Identite) -> Resultat {
    match methode {
        "server/discover" => cache(json!({"supportedVersions": [VERSION], "capabilities": {"tools": {}, "resources": {}},
            "instructions": "Supervision des services. Lire l'état avant de redémarrer."}), "public"),
        "tools/list" => {
            let permis = |o: &Value| droit(o["name"].as_str().unwrap_or_default()).is_some_and(|d| qui.droits.iter().any(|x| x == d));
            cache(json!({"tools": outils().into_iter().filter(permis).collect::<Vec<_>>()}), "private")
        }
        "tools/call" => appeler(params, client, qui),
        "resources/list" => {
            let liste: Vec<_> = journaux()?.iter().map(|n| json!({"uri": format!("journal:///{n}"), "name": n, "mimeType": "text/plain"})).collect();
            cache(json!({"resources": liste}), "private")
        }
        "resources/read" => cache(lire(&params["uri"])?, "private"),
        _ => protocole(-32601, &format!("méthode inconnue en version {VERSION}"), None),
    }
}

/// Vérifie l'enveloppe, puis répond. Une notification rend None.
fn valider(message: &Value, reponse: &mut Value, qui: &Identite) -> Result<Option<Value>, Echec> {
    let Some(methode) = message["method"].as_str().filter(|_| message["jsonrpc"] == "2.0") else {
        return protocole(-32600, "message JSON-RPC attendu", None);
    };
    let Some(id) = message.get("id") else { return Ok(None) };
    if !(id.is_string() || id.is_i64() || id.is_u64()) {
        return protocole(-32600, "id doit être un texte ou un entier", None);
    }
    reponse["id"] = id.clone();                                                           // Inconnu, il est omis : le schéma n'admet pas null.
    let params = &message["params"];
    let version = params["_meta"][CLE_VERSION].as_str();
    if version.map_or(methode == "initialize", |v| v != VERSION) {               // Un client ancien doit comprendre pourquoi.
        let demandee = version.or(params["protocolVersion"].as_str()).unwrap_or_default();
        return protocole(-32022, &format!("version non prise en charge ; ce serveur parle : {VERSION}"), Some(json!({"supported": [VERSION], "requested": demandee})));
    }
    let (Some(_), Some(client)) = (version, params["_meta"][CLE_CLIENT].as_object()) else {
        return protocole(-32602, "_meta doit porter protocolVersion et clientCapabilities", None);
    };
    repondre(methode, params, client, qui).map(Some)
}

/// Rend le statut HTTP et la réponse.
fn traiter(message: &Value, qui: &Identite) -> (u16, Option<Value>) {
    let debut = Instant::now();
    let mut reponse = json!({"jsonrpc": "2.0"});
    let (statut, verdict) = match valider(message, &mut reponse, qui) {
        Ok(None) => (202, "ok".into()),
        Ok(Some(mut r)) => {
            let demande = r.get("resultType").is_some();
            if !demande {
                r["resultType"] = json!("complete");
            }
            let verdict = if demande { "demande" } else if r["isError"] == true { "erreur_outil" } else { "ok" };
            r["_meta"] = json!({CLE_SERVEUR: {"name": "supervision", "version": "1.0.0"}});
            reponse["result"] = r;
            (200, verdict.to_string())
        }
        Err(Echec::Protocole(code, texte, data)) => {
            reponse["error"] = json!({"code": code, "message": texte});
            if let Some(data) = data {
                reponse["error"]["data"] = data;
            }
            (if code == -32601 { 404 } else { 400 }, code.to_string())
        }
        Err(Echec::Droit(d)) => {
            reponse["error"] = json!({"code": 403, "message": format!("droit manquant : {d}"), "data": {"droit": d}});
            (403, "droit_manquant".into())
        }
        Err(Echec::Interne(e)) => {
            eprintln!("{e}");                                                             // Le détail reste chez nous.
            reponse["error"] = json!({"code": -32603, "message": "erreur interne"});
            (500, "interne".into())
        }
    };
    let params = &message["params"];
    let cible = params.get("name").or(params.get("uri"));
    eprintln!("{}", json!({"audit": message["method"], "cible": cible, "qui": qui.nom, "verdict": verdict, "ms": debut.elapsed().as_millis() as u64}));
    (statut, (statut != 202).then_some(reponse))
}

fn mauvais_json() -> Value {
    json!({"jsonrpc": "2.0", "error": {"code": -32700, "message": "JSON illisible"}})
}

fn stdio() -> io::Result<()> {
    let droits = env::var("DROITS").unwrap_or_else(|_| "lire".into());
    let qui = Identite { nom: "local".into(), droits: mots(&droits) };                    // Pas de jeton : le poste a lancé ce programme.
    for ligne in io::stdin().lock().split(b'\n') {
        let reponse = match serde_json::from_slice(&ligne?) {
            Ok(message) => traiter(&message, &qui).1,
            Err(_) => Some(mauvais_json()),
        };
        if let Some(r) = reponse {
            let mut sortie = io::stdout().lock();
            writeln!(sortie, "{r}")?;
            sortie.flush()?;
        }
    }
    Ok(())
}

// ---- Le transport HTTP, sur la bibliothèque standard : une connexion, une demande, un fil ----

struct Demande {
    methode: String,
    chemin: String,
    entetes: BTreeMap<String, String>,
}

impl Demande {
    fn entete(&self, nom: &str) -> Option<&str> {
        self.entetes.get(&nom.to_ascii_lowercase()).map(String::as_str)
    }
}

fn lire_demande(flux: &mut impl BufRead) -> Option<Demande> {
    let mut lignes = Vec::new();
    let mut reste = flux.take(32 * 1024);                                                 // Des en-têtes sans fin ne rempliront pas la mémoire.
    loop {
        let mut ligne = String::new();
        reste.read_line(&mut ligne).ok().filter(|n| *n > 0)?;
        match ligne.trim_end() {
            "" => break,
            l => lignes.push(l.to_string()),
        }
    }
    let mut premiere = lignes.first()?.split(' ').map(String::from);
    let (methode, chemin) = (premiere.next()?, premiere.next()?);
    let entetes = lignes[1..].iter().filter_map(|l| l.split_once(':')).map(|(n, v)| (n.to_ascii_lowercase(), v.trim().to_string())).collect();
    Some(Demande { methode, chemin, entetes })
}

fn entete_mcp(valeur: &str) -> Option<String> {
    match valeur.strip_prefix("=?base64?").and_then(|v| v.strip_suffix("?=")) {
        Some(code) => String::from_utf8(deb64(code)?).ok(),
        None => Some(valeur.into()),
    }
}

/// L'en-tête sert aux intermédiaires, le corps sert au serveur : ils doivent dire la même chose.
fn ecart(message: &Value, d: &Demande) -> Option<String> {
    let methode = message["method"].as_str()?;
    if message.get("id").is_none() || methode == "initialize" {
        return None;
    }
    let params = &message["params"];
    let nom = match methode {
        "tools/call" | "prompts/get" => &params["name"],
        "resources/read" => &params["uri"],
        _ => &Value::Null,
    };
    let recus = [("MCP-Protocol-Version", d.entete("MCP-Protocol-Version").map(String::from), &params["_meta"][CLE_VERSION]),
        ("Mcp-Method", d.entete("Mcp-Method").map(String::from), &message["method"]), ("Mcp-Name", d.entete("Mcp-Name").and_then(entete_mcp), nom)];
    let (nom, ..) = recus.iter().find(|(_, recu, valeur)| !valeur.is_null() && valeur.as_str() != recu.as_deref())?;
    Some(format!("l'en-tête {nom} manque ou contredit le corps"))
}

/// RFC 6750 et 9728 : le refus dit où obtenir un jeton, et avec quels droits.
fn defi(droits: &str, erreur: &str) -> String {
    let racine: Vec<_> = reglage("RESSOURCE").splitn(4, '/').take(3).map(String::from).collect();
    let erreur = if erreur.is_empty() { String::new() } else { format!(", error=\"{erreur}\"") };
    format!("WWW-Authenticate: Bearer resource_metadata=\"{}{DESCRIPTION}\", scope=\"{droits}\"{erreur}\r\n", racine.join("/"))
}

fn identifier(autorisation: &str) -> Option<Identite> {
    let (genre, jeton) = autorisation.split_once(' ')?;
    let c = ouvrir(jeton.trim(), &reglage("SECRET_JETONS"))?;
    // Un jeton destiné à un autre service ne vaut rien ici.
    let valable = genre.eq_ignore_ascii_case("bearer") && c["iss"] == reglage("EMETTEUR").as_str() && c["aud"] == reglage("RESSOURCE").as_str();
    valable.then_some(Identite { nom: c["sub"].as_str()?.into(), droits: mots(c["scope"].as_str().unwrap_or_default()) })
}

fn repondre_http(flux: &mut impl BufRead) -> Option<(u16, Option<Value>, String)> {
    let d = lire_demande(flux)?;
    let vide = |statut| Some((statut, None, String::new()));
    if d.methode == "GET" && d.chemin == DESCRIPTION {
        return Some((200, Some(json!({"resource": reglage("RESSOURCE"), "authorization_servers": [reglage("EMETTEUR")],
            "scopes_supported": ["lire"], "bearer_methods_supported": ["header"]})), String::new()));
    }
    if d.chemin != "/mcp" {
        return vide(404);
    }
    if d.methode != "POST" {
        return Some((405, None, "Allow: POST\r\n".into()));
    }
    if d.entete("Origin").is_some_and(|o| !reglage("ORIGINES").split(',').any(|p| p == o)) {
        return vide(403);                                                                 // Une page web hostile, dans le navigateur d'un collègue.
    }
    let autorisation = d.entete("Authorization");
    let Some(qui) = autorisation.and_then(identifier) else {
        return Some((401, None, defi("lire", if autorisation.is_some() { "invalid_token" } else { "" })));
    };
    let Some(taille) = d.entete("Content-Length").and_then(|t| t.parse::<usize>().ok()) else { return vide(411) };
    if taille > OCTETS_MAX {
        return vide(413);
    }
    let mut octets = vec![0; taille];
    flux.read_exact(&mut octets).ok()?;
    let Ok(message) = serde_json::from_slice::<Value>(&octets) else { return Some((400, Some(mauvais_json()), String::new())) };
    if let Some(faute) = ecart(&message, &d) {
        return Some((400, Some(json!({"jsonrpc": "2.0", "id": message["id"], "error": {"code": -32020, "message": faute}})), String::new()));
    }
    let (statut, reponse) = traiter(&message, &qui);
    let mut entetes = String::new();
    if let (403, Some(r)) = (statut, &reponse) {
        let mut droits = qui.droits;
        droits.extend(mots(r["error"]["data"]["droit"].as_str().unwrap_or_default()));
        droits.sort();
        droits.dedup();
        entetes = defi(&droits.join(" "), "insufficient_scope");
    }
    Some((statut, reponse, entetes))
}

fn servir(flux: TcpStream) -> io::Result<()> {
    flux.set_read_timeout(Some(Duration::from_secs(10)))?;
    let mut entree = BufReader::new(flux);
    if let Some((statut, corps, mut entetes)) = repondre_http(&mut entree) {
        let corps = corps.map(|c| c.to_string()).unwrap_or_default();
        if !corps.is_empty() {
            entetes += "Content-Type: application/json\r\n";
        }
        write!(entree.get_mut(), "HTTP/1.1 {statut} X\r\n{entetes}Content-Length: {}\r\nConnection: close\r\n\r\n{corps}", corps.len())?;
    }
    Ok(())
}

fn main() -> io::Result<()> {
    let arguments: Vec<String> = env::args().collect();
    let [_, mode, port] = &arguments[..] else { return stdio() };
    if mode != "http" {
        return stdio();
    }
    let adresse = env::var("ADRESSE").unwrap_or_else(|_| "127.0.0.1".into());
    let ecoute = TcpListener::bind(format!("{adresse}:{port}"))?;
    eprintln!("prêt");
    for flux in ecoute.incoming() {
        let flux = flux?;
        thread::spawn(move || servir(flux));
    }
    Ok(())
}
