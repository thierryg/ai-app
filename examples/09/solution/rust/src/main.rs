//! Une petite gateway LLM : clés par équipe, quota, budget, repli, coûts. Usage : PORT=8100 gateway config.json
mod http;

use http::Requete;
use serde::Deserialize;
use serde_json::{Map, Value, json};
use std::collections::{HashMap, VecDeque};
use std::io::{self, BufRead, BufReader, Read};
use std::net::TcpListener;
use std::sync::{Arc, Mutex, MutexGuard};
use std::time::{Duration, Instant, SystemTime};
use std::{env, fs};

const TAILLE_MAX: usize = 1024 * 1024;

#[derive(Deserialize)]
struct Config {
    equipes: HashMap<String, Equipe>,
    modeles: HashMap<String, Vec<Cible>>,
    #[serde(default)]
    routage: HashMap<String, Regle>,
    sortie_max: i64,
    echecs_max: u32,
    repos_ms: u64,
}
#[derive(Deserialize)]
struct Equipe { cle_sha256: String, budget_jour: f64, requetes_minute: usize, modeles: Vec<String> }
#[derive(Deserialize)]
struct Regle { simple: String, difficile: String, longueur: usize, mots: Vec<String> }
#[derive(Deserialize)]
struct Cible { nom: String, url: String, modele: String, cle_env: Option<String>, entree: f64, cache: f64, sortie: f64, delai_ms: u64 }

#[derive(Default, Clone, Copy)]
struct Facture { entree: i64, cache: i64, sortie: i64, cout: i64 }

impl Cible {
    /// 1 $ par million de jetons = 1 000 nanodollars par jeton. Des entiers : aucune erreur d'arrondi cumulée.
    fn tarif(prix: f64) -> i64 { (prix * 1000.0).round() as i64 }

    /// None si les compteurs sont inutilisables.
    fn facturer(&self, reponse: &Value) -> Option<Facture> {
        let usage = &reponse["usage"];
        let lire = |v: &Value| v.as_i64().filter(|n| *n >= 0);
        let (entree, sortie) = (lire(&usage["prompt_tokens"])?, lire(&usage["completion_tokens"])?);
        let cache = lire(&usage["prompt_tokens_details"]["cached_tokens"]).unwrap_or(0).min(entree);
        Some(Facture { entree, cache, sortie, cout: (entree - cache) * Self::tarif(self.entree) + cache * Self::tarif(self.cache) + sortie * Self::tarif(self.sortie) })
    }
}

struct Refus { code: u16, genre: &'static str, message: &'static str, attente: Option<u64> }

fn refus(code: u16, genre: &'static str, message: &'static str) -> Refus {
    Refus { code, genre, message, attente: None }
}

#[derive(Default)]
struct Compte { jour: u64, depense: i64, reserve: i64, requetes: i64, jetons: [i64; 3], arrivees: VecDeque<Instant> }

impl Compte {
    fn nouveau_jour(&mut self) {
        let jour = SystemTime::UNIX_EPOCH.elapsed().map_or(0, |d| d.as_secs() / 86_400);
        if jour != self.jour {       // Les réservations en cours survivent à minuit.
            (self.jour, self.depense, self.requetes, self.jetons) = (jour, 0, 0, [0; 3]);
        }
    }

    fn quota(&mut self, par_minute: usize) -> Result<(), Refus> {
        const MINUTE: Duration = Duration::from_secs(60);
        while self.arrivees.front().is_some_and(|t| t.elapsed() >= MINUTE) {
            self.arrivees.pop_front();
        }
        if self.arrivees.len() >= par_minute {
            let attente = self.arrivees.front().map_or(60, |t| 60 - t.elapsed().as_secs().min(59));
            return Err(Refus { attente: Some(attente), ..refus(429, "quota", "trop de requêtes pour cette équipe") });
        }
        self.arrivees.push_back(Instant::now());
        Ok(())
    }

    fn reserver(&mut self, montant: i64, budget: i64) -> Result<(), Refus> {
        self.nouveau_jour();
        if self.depense + self.reserve + montant > budget {
            return Err(refus(402, "budget", "budget du jour insuffisant pour cette requête"));
        }
        self.reserve += montant;
        Ok(())
    }
}

#[derive(Default)]
struct Etat { echecs: u32, repos_jusqu_a: Option<Instant> }

/// Tout ce qui change. Rust interdit d'y toucher sans passer par le verrou : l'oubli ne compile pas.
#[derive(Default)]
struct Registre { comptes: HashMap<String, Compte>, etats: HashMap<String, Etat> }

struct Gateway { config: Config, registre: Mutex<Registre> }

/// Ce que l'on sait d'une demande. Drop solde le compte : aucun chemin de sortie ne peut l'oublier.
struct Suivi<'a> {
    gateway: &'a Gateway, equipe: Option<&'a str>, cible: Option<&'a str>, statut: u16, tentatives: u32, reserve: i64, facture: Facture, debut: Instant,
}

impl Drop for Suivi<'_> {
    fn drop(&mut self) {
        let f = self.facture;
        let mut registre = self.gateway.registre();
        if let Some(compte) = self.equipe.and_then(|e| registre.comptes.get_mut(e)) {
            compte.reserve -= self.reserve;
            compte.depense += f.cout;
            compte.requetes += i64::from(self.statut == 200);
            compte.jetons = [compte.jetons[0] + f.entree, compte.jetons[1] + f.cache, compte.jetons[2] + f.sortie];
        }
        // Ni la clé, ni le texte : seulement de quoi expliquer la facture.
        println!("{}", json!({"equipe": self.equipe, "cible": self.cible, "statut": self.statut, "tentatives": self.tentatives, "entree": f.entree, "cache": f.cache,
                              "sortie": f.sortie, "cout": f.cout, "ms": self.debut.elapsed().as_millis() as u64}));
    }
}

/// Ce que l'appel a donné.
enum Issue { Corps(u16, Vec<u8>, Vec<(&'static str, String)>), DejaRepondu }

impl Gateway {
    fn registre(&self) -> MutexGuard<'_, Registre> {
        self.registre.lock().unwrap_or_else(|empoisonne| empoisonne.into_inner())
    }

    fn identifier(&self, r: &Requete) -> Result<(&str, &Equipe), Refus> {
        let cle = r.entete("authorization").trim_start_matches("Bearer ").trim();
        // La configuration ne contient que des empreintes.
        let hexa: String = ring::digest::digest(&ring::digest::SHA256, cle.as_bytes()).as_ref().iter().map(|o| format!("{o:02x}")).collect();
        self.config.equipes.iter().find(|(_, e)| e.cle_sha256 == hexa).map(|(nom, e)| (nom.as_str(), e)).ok_or_else(|| refus(401, "cle", "clé absente ou inconnue"))
    }

    /// L'alias « auto » devient un alias réel, par une règle lisible.
    fn choisir<'a>(&'a self, demande: &'a str, corps: &Map<String, Value>) -> &'a str {
        let Some(regle) = self.config.routage.get(demande) else { return demande };
        let contenu = corps["messages"].as_array().and_then(|m| m.last()).map_or(&Value::Null, |m| &m["content"]);
        let texte = contenu.as_str().map_or_else(|| contenu.to_string(), String::from).to_lowercase();
        if texte.chars().count() > regle.longueur || regle.mots.iter().any(|m| texte.contains(m.as_str())) { &regle.difficile } else { &regle.simple }
    }

    fn preparer(&self, equipe: &Equipe, brut: &[u8]) -> Result<(Map<String, Value>, &[Cible]), Refus> {
        let illisible = || refus(400, "requete", "JSON avec « model » et « messages » attendu");
        let mut corps: Map<String, Value> = serde_json::from_slice(brut).map_err(|_| illisible())?;
        if !corps.get("messages").and_then(Value::as_array).and_then(|m| m.last()).is_some_and(Value::is_object) {
            return Err(illisible());
        }
        let demande = corps.get("model").and_then(Value::as_str).filter(|m| equipe.modeles.iter().any(|x| x == m))
            .ok_or_else(|| refus(403, "modele", "modèle non autorisé pour cette équipe"))?.to_string();
        if corps.get("n").is_some_and(|n| *n != json!(1)) {      // n = 50 multiplierait la sortie, donc la dépense, par 50.
            return Err(refus(400, "requete", "« n » doit valoir 1"));
        }
        let maximum = self.config.sortie_max;
        let voulu = corps.remove("max_completion_tokens").filter(|v| !v.is_null()).or_else(|| corps.remove("max_tokens")).filter(|v| !v.is_null());
        let voulu = voulu.map_or(Some(maximum), |v| v.as_i64().filter(|n| *n >= 1)).ok_or_else(|| refus(400, "requete", "« max_tokens » doit être un entier positif"))?;
        corps.insert("max_tokens".into(), voulu.min(maximum).into());
        if corps.get("stream") == Some(&Value::Bool(true)) {     // Sans ce compteur, un flux n'a pas de prix.
            corps.insert("stream_options".into(), json!({"include_usage": true}));
        }
        let cibles = self.config.modeles.get(self.choisir(&demande, &corps)).ok_or_else(|| refus(403, "modele", "alias sans cible dans la configuration"))?;
        Ok((corps, cibles))
    }

    fn appeler(cible: &Cible, corps: &Map<String, Value>, flux: bool) -> Result<ureq::http::Response<ureq::Body>, ureq::Error> {
        let delai = Some(Duration::from_millis(cible.delai_ms));
        let reglages = ureq::Agent::config_builder().http_status_as_error(false).timeout_connect(delai).timeout_recv_response(delai);
        // Un flux peut durer longtemps : seul le silence entre deux lectures est limité.
        let reglages = if flux { reglages.timeout_per_read(delai) } else { reglages.timeout_global(delai) };
        let mut demande = ureq::Agent::from(reglages.build()).post(format!("{}/chat/completions", cible.url));
        if let Some(nom) = &cible.cle_env {
            demande = demande.header("Authorization", format!("Bearer {}", env::var(nom).unwrap_or_default()));
        }
        demande.send_json(corps)
    }

    fn noter(&self, cible: &Cible, reussi: bool) {
        let mut registre = self.registre();
        let etat = registre.etats.entry(cible.nom.clone()).or_default();
        etat.echecs = if reussi { 0 } else { etat.echecs + 1 };
        if etat.echecs >= self.config.echecs_max {
            etat.repos_jusqu_a = Some(Instant::now() + Duration::from_millis(self.config.repos_ms));
        }
    }

    /// Recopie le flux ligne à ligne et retient le compteur au passage.
    fn relayer(client: &Requete, cible: &Cible, reponse: impl Read, suivi: &mut Suivi) -> io::Result<()> {
        client.commencer_flux(&[("X-Fournisseur", cible.nom.clone()), ("X-Tentatives", suivi.tentatives.to_string())])?;
        let (mut lecteur, mut ligne) = (BufReader::new(reponse), Vec::new());
        while lecteur.read_until(b'\n', &mut ligne).is_ok_and(|n| n > 0) {
            if let Some(donnee) = ligne.strip_prefix(b"data: ")
                && let Some(facture) = serde_json::from_slice(donnee).ok().and_then(|bloc| cible.facturer(&bloc)) {
                suivi.facture = facture;
            }
            client.envoyer(&ligne)?;                             // Client parti : la réponse du modèle est abandonnée, sa connexion se ferme.
            ligne.clear();
        }
        Ok(())
    }

    /// Parcourt les cibles dans l'ordre.
    fn essayer<'a>(&'a self, client: &Requete, cibles: &'a [Cible], corps: &mut Map<String, Value>, suivi: &mut Suivi<'a>) -> Result<Issue, Refus> {
        let flux = corps.get("stream") == Some(&Value::Bool(true));
        for cible in cibles {
            if self.registre().etats.get(&cible.nom).and_then(|e| e.repos_jusqu_a).is_some_and(|t| t > Instant::now()) {
                continue;                                        // Inutile d'attendre son délai.
            }
            suivi.tentatives += 1;
            corps.insert("model".into(), cible.modele.clone().into());
            let Ok(reponse) = Self::appeler(cible, corps, flux) else {
                self.noter(cible, false);
                continue;
            };
            let code = reponse.status().as_u16();
            // Si le compteur manque, la réservation est facturée : mieux vaut surestimer qu'ignorer.
            let surestimee = Facture { cout: suivi.reserve, ..Facture::default() };
            if flux && code == 200 {
                self.noter(cible, true);
                (suivi.cible, suivi.statut, suivi.facture) = (Some(cible.nom.as_str()), 200, surestimee);
                let _ = Self::relayer(client, cible, reponse.into_body().into_reader(), suivi);    // La dépense a eu lieu, même si le client est parti.
                return Ok(Issue::DejaRepondu);
            }
            let contenu = reponse.into_body().read_to_vec();
            let lu = contenu.as_ref().ok().and_then(|c| serde_json::from_slice::<Value>(c).ok());
            let bon = code == 200 && lu.is_some();               // Un 200 illisible est une panne comme une autre.
            let fautive = matches!(code, 400 | 404 | 413 | 422); // La requête est fautive : elle le serait ailleurs aussi.
            self.noter(cible, bon || fautive);                   // Un 401 est un échec : c'est notre clé, pas celle du client.
            if let Ok(contenu) = contenu && (bon || fautive) {
                (suivi.cible, suivi.statut) = (Some(cible.nom.as_str()), code);
                if bon {
                    suivi.facture = lu.and_then(|l| cible.facturer(&l)).unwrap_or(surestimee);
                }
                let entetes = vec![("X-Fournisseur", cible.nom.clone()), ("X-Tentatives", suivi.tentatives.to_string()), ("X-Cout", suivi.facture.cout.to_string())];
                return Ok(Issue::Corps(code, contenu, entetes));
            }
        }
        Err(Refus { attente: Some(1), ..refus(if suivi.tentatives > 0 { 502 } else { 503 }, "fournisseurs", "aucun modèle disponible") })
    }

    fn discuter<'a>(&'a self, r: &Requete, suivi: &mut Suivi<'a>) -> Result<Issue, Refus> {
        let (nom, equipe) = self.identifier(r)?;
        suivi.equipe = Some(nom);
        if r.chemin != "/v1/chat/completions" {
            return Err(refus(404, "chemin", "chemin inconnu"));
        }
        let brut = r.corps.as_deref().ok_or_else(|| refus(413, "taille", "corps absent ou trop grand"))?;
        let (mut corps, cibles) = self.preparer(equipe, brut)?;
        // Au pire : un jeton par octet lu, la sortie maximale, et la cible la plus chère.
        let sortie = corps["max_tokens"].as_i64().unwrap_or(self.config.sortie_max);
        let pire = cibles.iter().map(|c| brut.len() as i64 * Cible::tarif(c.entree) + sortie * Cible::tarif(c.sortie)).max().unwrap_or(0);
        {
            let mut registre = self.registre();                  // Vérifier et réserver d'un seul geste : sinon, dix requêtes verraient le même budget libre.
            let compte = registre.comptes.entry(nom.into()).or_default();
            compte.quota(equipe.requetes_minute)?;
            compte.reserver(pire, (equipe.budget_jour * 1e9).round() as i64)?;
            suivi.reserve = pire;
        }
        self.essayer(r, cibles, &mut corps, suivi)
    }

    fn couts(&self, r: &Requete) -> Result<Value, Refus> {
        let (nom, equipe) = self.identifier(r)?;
        if r.chemin != "/couts" {
            return Err(refus(404, "chemin", "chemin inconnu"));
        }
        let mut registre = self.registre();
        let c = registre.comptes.entry(nom.into()).or_default();
        c.nouveau_jour();
        Ok(json!({"equipe": nom, "budget": (equipe.budget_jour * 1e9).round() as i64, "depense": c.depense, "reserve": c.reserve, "requetes": c.requetes,
                  "entree": c.jetons[0], "cache": c.jetons[1], "sortie": c.jetons[2]}))
    }
}

fn traiter(gateway: &Arc<Gateway>, r: Requete) -> io::Result<()> {
    let refuser = |x: Refus| {
        let attente: Vec<_> = x.attente.map(|s| ("Retry-After", s.to_string())).into_iter().collect();
        r.repondre(x.code, json!({"error": {"type": x.genre, "message": x.message}}).to_string().as_bytes(), "application/json", &attente)
    };
    if r.methode == "GET" {
        return match (r.chemin.as_str(), gateway.couts(&r)) {
            ("/sante", _) => r.repondre(200, br#"{"etat": "ok"}"#, "application/json", &[]),
            (_, Ok(bilan)) => r.repondre(200, bilan.to_string().as_bytes(), "application/json", &[]),
            (_, Err(x)) => refuser(x),
        };
    }
    let mut suivi = Suivi { gateway, equipe: None, cible: None, statut: 0, tentatives: 0, reserve: 0, facture: Facture::default(), debut: Instant::now() };
    let resultat = gateway.discuter(&r, &mut suivi);
    if let Err(x) = &resultat {
        suivi.statut = x.code;
    }
    drop(suivi);                     // Solder avant de répondre : un client qui demande aussitôt ses coûts doit y voir cette requête.
    match resultat {
        Ok(Issue::Corps(code, contenu, entetes)) => r.repondre(code, &contenu, "application/json", &entetes),
        Ok(Issue::DejaRepondu) => Ok(()),
        Err(x) => refuser(x),
    }
}

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let chemin = env::args().nth(1).ok_or("Usage : PORT=8100 gateway config.json")?;
    let config: Config = serde_json::from_slice(&fs::read(chemin)?)?;
    let ecoute = TcpListener::bind(format!("{}:{}", env::var("HOTE").unwrap_or("127.0.0.1".into()), env::var("PORT").unwrap_or("8100".into())))?;
    println!("gateway prête sur le port {}", ecoute.local_addr()?.port());
    http::servir(ecoute, TAILLE_MAX, Arc::new(Gateway { config, registre: Mutex::default() }), traiter);
    Ok(())
}
