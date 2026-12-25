//! Un relecteur : il lit une modification, interroge un modèle fichier par fichier, et ne garde que les remarques vérifiables.
use serde_json::{Value, json};
use std::collections::HashSet;
use std::io::Read;
use std::time::Duration;

const GRAVITES: [&str; 3] = ["bloquant", "important", "mineur"];
const SECRETS: [&str; 7] = ["secret", "token", "password", "motdepasse", "mot_de_passe", "api_key", "cle_api"];

struct Ligne {
    signe: u8,
    numero: u64, // dans la nouvelle version ; 0 pour une ligne disparue
    texte: String,
}

struct Remarque {
    fichier: String,
    ligne: u64,
    gravite: usize,
    probleme: String,
    scenario: String,
    source: &'static str,
}

// ---- Lire la modification ----

/// Un nombre et ce qui le suit.
fn nombre(texte: &str) -> Option<(u64, &str)> {
    let fin = texte.find(|c: char| !c.is_ascii_digit()).unwrap_or(texte.len());
    Some((texte[..fin].parse().ok()?, &texte[fin..]))
}

/// Un début et une longueur : « 12,3 », ou « 12 » pour une seule ligne.
fn plage(texte: &str) -> Option<(u64, u64, &str)> {
    let (debut, reste) = nombre(texte)?;
    match reste.strip_prefix(',') {
        Some(suite) => nombre(suite).map(|(taille, reste)| (debut, taille, reste)),
        None => Some((debut, 1, reste)),
    }
}

/// « @@ -a,b +c,d @@ » donne (b, c, d).
fn entete(ligne: &str) -> Option<(u64, u64, u64)> {
    let (_, ancien, reste) = plage(ligne.strip_prefix("@@ -")?)?;
    let (debut, nouveau, reste) = plage(reste.strip_prefix(" +")?)?;
    reste.starts_with(" @@").then_some((ancien, debut, nouveau))
}

/// Suit les compteurs de « @@ », pas l'apparence des lignes.
fn lire(texte: &str) -> Result<Vec<(String, Vec<Ligne>)>, String> {
    let mut fichiers: Vec<(String, Vec<Ligne>)> = vec![];
    let (mut ouvert, mut ancien, mut nouveau, mut numero) = (false, 0, 0, 0);
    for (i, l) in texte.split('\n').enumerate() {
        if ancien > 0 || nouveau > 0 {
            let signe = l.bytes().next().unwrap_or(0);
            match signe {
                b'\\' => continue, // « \ No newline at end of file »
                b'+' if nouveau > 0 => nouveau -= 1,
                b'-' if ancien > 0 => ancien -= 1,
                b' ' => (ancien, nouveau) = (u64::saturating_sub(ancien, 1), u64::saturating_sub(nouveau, 1)),
                _ => return Err(format!("ligne {} : modification coupée", i + 1)),
            }
            if ouvert && let Some((_, lignes)) = fichiers.last_mut() {
                lignes.push(Ligne { signe, numero: if signe == b'-' { 0 } else { numero }, texte: l[1..].to_string() });
            }
            numero += u64::from(signe != b'-');
        } else if let Some(nom) = l.strip_prefix("+++ ") {
            let nom = nom.split('\t').next().unwrap_or(nom);
            ouvert = nom != "/dev/null"; // Un fichier supprimé n'a plus rien à relire.
            if ouvert {
                fichiers.push((nom.strip_prefix("b/").unwrap_or(nom).to_string(), vec![]));
            }
        } else if let Some(trouve) = entete(l) {
            if !ouvert && fichiers.is_empty() && !texte.contains("+++ ") {
                return Err(format!("ligne {} : aucun nom de fichier", i + 1));
            }
            (ancien, numero, nouveau) = trouve;
        }
    }
    if ancien > 0 || nouveau > 0 { Err("modification coupée".into()) } else { Ok(fichiers) }
}

/// Rend le texte sans son secret, s'il en contient un. Ce qui part chez un fournisseur ne revient pas.
fn masquer(texte: &str) -> Option<String> {
    let bas = texte.to_ascii_lowercase();
    let apres = SECRETS.iter().filter_map(|s| bas.find(s).map(|i| i + s.len())).min()?;
    let valeur = apres + texte[apres..].find(['=', ':'])? + 1;
    let debut = valeur + texte[valeur..].find(|c| c != ' ')?;
    let guillemet = texte[debut..].chars().next().filter(|c| matches!(c, '"' | '\''))?;
    let fin = debut + 1 + texte[debut + 1..].find(guillemet)?;
    (texte[debut + 1..fin].chars().count() >= 8).then(|| format!("{}***{}", &texte[..=debut], &texte[fin..]))
}

fn ignore(nom: &str, motifs: &Value) -> bool {
    motifs.as_array().into_iter().flatten().filter_map(Value::as_str).any(|m| match (m.strip_prefix('*'), m.strip_suffix('*')) {
        (Some(fin), _) => nom.ends_with(fin),
        (_, Some(debut)) => nom.starts_with(debut),
        _ => nom == m,
    })
}

// ---- Interroger ----

/// Lit la réponse du modèle, ou dit pourquoi elle ne vaut rien.
fn remarques(corps: &str) -> Result<Vec<Value>, String> {
    let illisible = || "réponse illisible".to_string();
    let lue: Value = serde_json::from_str(corps).map_err(|_| illisible())?;
    let choix = lue["choices"].get(0).ok_or_else(illisible)?;
    if choix["finish_reason"] != "stop" {
        return Err("réponse coupée".into());
    }
    let revue: Value = choix["message"]["content"].as_str().and_then(|c| serde_json::from_str(c).ok()).ok_or_else(illisible)?;
    revue["remarques"].as_array().cloned().ok_or_else(illisible)
}

/// Un second essai si le serveur est occupé, jamais trois.
fn demander(regles: &Value, nom: &str, lignes: &[Ligne], appels: &mut u32) -> Result<Vec<Value>, String> {
    let mut demande = format!("Fichier : {nom}");
    for l in lignes {
        let numero = if l.numero > 0 { l.numero.to_string() } else { String::new() };
        demande += &format!("\n{} {numero:>4}| {}", l.signe as char, l.texte);
    }
    let corps = json!({
        "model": std::env::var("LLM_MODEL").unwrap_or("faux-llm-1".into()), "temperature": 0, "max_tokens": regles["jetons"],
        "response_format": {"type": "json_schema", "json_schema": {"name": "revue", "strict": true, "schema": regles["schema"]}},
        "messages": [{"role": "system", "content": regles["consigne"]}, {"role": "user", "content": demande}]
    });
    let adresse = std::env::var("LLM_BASE_URL").unwrap_or_default() + "/chat/completions";
    let mut raison = String::new();
    for _ in 0..2 {
        *appels += 1;
        let mut requete = ureq::post(&adresse).config().timeout_global(Some(Duration::from_secs(120))).http_status_as_error(false).build();
        if let Ok(cle) = std::env::var("LLM_API_KEY") && !cle.is_empty() {
            requete = requete.header("Authorization", format!("Bearer {cle}"));
        }
        let recue = requete.send_json(&corps).and_then(|mut r| Ok((r.status().as_u16(), r.body_mut().read_to_string()?)));
        match recue {
            Ok((200, corps)) => return remarques(&corps),
            Ok((code, _)) => {
                raison = format!("HTTP {code}");
                if code != 429 && code < 500 {
                    break;
                }
            }
            Err(_) => raison = "serveur injoignable".into(),
        }
    }
    Err(raison)
}

// ---- Vérifier : une remarque se mérite ----

/// Rend la remarque, au bon numéro de ligne, ou le numéro annoncé et la raison de l'écarter.
fn verifier(regles: &Value, r: &Value, fichier: &str, visibles: &[&Ligne]) -> Result<Remarque, (u64, &'static str)> {
    let mut ligne = r["ligne"].as_u64().unwrap_or(0);
    let gravite = GRAVITES.iter().position(|g| r["gravite"] == *g);
    let (Some(citation), Some(probleme), Some(scenario), Some(gravite), true) = (r["citation"].as_str(), r["probleme"].as_str(), r["scenario"].as_str(), gravite, ligne > 0) else {
        return Err((ligne, "mal formée"));
    };
    if scenario.trim().is_empty() {
        return Err((ligne, "sans scénario")); // « Ce serait mieux autrement » n'est pas un défaut.
    }
    let citation = citation.trim();
    let places: Vec<u64> = visibles.iter().filter(|v| !citation.is_empty() && v.texte.contains(citation)).map(|v| v.numero).collect();
    if !places.contains(&ligne) {
        // Les modèles comptent mal, mais recopient bien : la citation corrige le numéro.
        ligne = match places[..] {
            [] => return Err((ligne, "citation introuvable")),
            [seule] => seule,
            _ => return Err((ligne, "citation ambiguë")),
        };
    }
    if GRAVITES.iter().position(|g| regles["gravite_min"] == *g).is_some_and(|seuil| gravite > seuil) {
        return Err((ligne, "sous le seuil"));
    }
    Ok(Remarque { fichier: fichier.into(), ligne, gravite, probleme: probleme.into(), scenario: scenario.into(), source: "modele" })
}

fn relire(regles: &Value, texte: &str) -> Result<Value, String> {
    let (mut gardees, mut ecartees, mut non_relus, mut appels) = (vec![], vec![], vec![], 0);
    for (nom, mut lignes) in lire(texte)? {
        if ignore(&nom, &regles["ignorer"]) {
            continue;
        }
        for l in &mut lignes {
            let Some(propre) = masquer(&l.texte) else { continue };
            l.texte = propre;
            if l.signe == b'+' {
                // Une règle suffit : on ne demande pas à un modèle ce qu'un programme sait.
                gardees.push(Remarque { fichier: nom.clone(), ligne: l.numero, gravite: 0, probleme: "secret écrit dans le code".into(), scenario: "quiconque lit le dépôt peut s'en servir".into(), source: "regle" });
            }
        }
        if lignes.iter().all(|l| l.signe == b' ') {
            continue;
        }
        let visibles: Vec<&Ligne> = lignes.iter().filter(|l| l.signe != b'-').collect();
        match demander(regles, &nom, &lignes, &mut appels) {
            Err(raison) => non_relus.push(json!({"fichier": nom, "raison": raison})),
            Ok(brutes) => {
                for brute in &brutes {
                    match verifier(regles, brute, &nom, &visibles) {
                        Ok(r) => gardees.push(r),
                        Err((ligne, raison)) => ecartees.push(json!({"fichier": nom, "ligne": ligne, "raison": raison})),
                    }
                }
            }
        }
    }
    gardees.sort_by(|a, b| (a.gravite, &a.fichier, a.ligne).cmp(&(b.gravite, &b.fichier, b.ligne)));
    let maximum = regles["maximum"].as_u64().unwrap_or(5) as usize;
    let (mut finales, mut vues, mut bloque) = (vec![], HashSet::new(), false);
    for r in &gardees {
        let raison = if !vues.insert((&r.fichier, r.ligne)) {
            "doublon"
        } else if finales.len() >= maximum && r.gravite > 0 {
            "au-delà du maximum"
        } else {
            bloque |= r.gravite == 0;
            finales.push(json!({"fichier": r.fichier, "ligne": r.ligne, "gravite": GRAVITES[r.gravite], "probleme": r.probleme, "scenario": r.scenario, "source": r.source}));
            continue;
        };
        ecartees.push(json!({"fichier": r.fichier, "ligne": r.ligne, "raison": raison}));
    }
    let verdict = if bloque { "bloquer" } else if !non_relus.is_empty() { "incomplet" } else if !finales.is_empty() { "commenter" } else { "rien" };
    Ok(json!({"verdict": verdict, "remarques": finales, "ecartees": ecartees, "non_relus": non_relus, "appels": appels}))
}

fn main() {
    let chemin = std::env::var("REGLES").expect("REGLES : chemin du fichier de règles");
    let regles: Value = serde_json::from_str(&std::fs::read_to_string(chemin).expect("règles")).expect("règles JSON");
    let mut octets = vec![];
    std::io::stdin().read_to_end(&mut octets).expect("entrée");
    match relire(&regles, &String::from_utf8_lossy(&octets)) {
        Ok(bilan) => {
            println!("{bilan}");
            std::process::exit(i32::from(bilan["verdict"] == "bloquer" || bilan["verdict"] == "incomplet"));
        }
        Err(raison) => {
            eprintln!("{raison}");
            std::process::exit(2);
        }
    }
}
