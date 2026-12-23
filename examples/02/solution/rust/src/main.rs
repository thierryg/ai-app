//! Client résilient : délai, reprise avec attente dispersée, disjoncteur et concurrence limitée.
use serde_json::json;
use std::collections::hash_map::RandomState;
use std::env;
use std::hash::{BuildHasher, Hasher};
use std::process::ExitCode;
use std::sync::Mutex;
use std::sync::atomic::{AtomicUsize, Ordering::Relaxed};
use std::thread;
use std::time::{Duration, Instant};

const ATTENTE_MAXIMALE: Duration = Duration::from_secs(5);

/// L'énumération rend les états impossibles à mélanger : « à l'essai » n'existe que si l'on a été ouvert.
enum Etat {
    Ferme { echecs: usize },
    Ouvert { depuis: Instant },
    Essai,
}

struct Disjoncteur {
    seuil: usize,
    repos: Duration,
    etat: Mutex<Etat>,
}

impl Disjoncteur {
    fn autoriser(&self) -> bool {
        let mut etat = self.etat.lock().unwrap();
        match *etat {
            Etat::Ferme { .. } => true,
            Etat::Ouvert { depuis } if depuis.elapsed() >= self.repos => {
                *etat = Etat::Essai;
                true
            }
            _ => false,
        }
    }

    fn signaler(&self, succes: bool) {
        let mut etat = self.etat.lock().unwrap();
        *etat = match *etat {
            _ if succes => Etat::Ferme { echecs: 0 },
            Etat::Ferme { echecs } if echecs + 1 < self.seuil => Etat::Ferme { echecs: echecs + 1 },
            Etat::Ouvert { depuis } => Etat::Ouvert { depuis },
            _ => Etat::Ouvert { depuis: Instant::now() },
        };
    }
}

enum Resultat {
    Reussie,
    Echouee,
    Refusee,
}

struct Client {
    agent: ureq::Agent,
    adresse: String,
    modele: String,
    cle: Option<String>,
    essais: u32,
    attente: Duration,
    disjoncteur: Disjoncteur,
    tentatives: AtomicUsize,
}

fn passagere(code: u16) -> bool {
    code == 0 || code == 429 || code >= 500
}

/// Nombre entre 0 et 1, tiré du générateur que la bibliothèque standard utilise pour ses tables.
fn hasard() -> f64 {
    RandomState::new().build_hasher().finish() as f64 / u64::MAX as f64
}

impl Client {
    /// Un seul essai. Le code 0 signifie que le serveur n'a pas répondu.
    fn appeler(&self, question: &str) -> (u16, Duration) {
        let mut requete = self.agent.post(&self.adresse);
        if let Some(cle) = &self.cle {
            requete = requete.header("Authorization", format!("Bearer {cle}"));
        }
        let corps = json!({"model": self.modele, "messages": [{"role": "user", "content": question}]});
        let Ok(mut reponse) = requete.send_json(corps) else { return (0, Duration::ZERO) };
        if reponse.body_mut().read_to_vec().is_err() {
            return (0, Duration::ZERO);
        }
        let entete = reponse.headers().get("retry-after").and_then(|v| v.to_str().ok());
        let secondes = entete.and_then(|v| v.parse::<u32>().ok()).unwrap_or(0);
        (reponse.status().as_u16(), Duration::from_secs(secondes.into()))
    }

    fn demander(&self, question: &str) -> Resultat {
        let mut plein = self.attente;
        for essai in 1.. {
            if !self.disjoncteur.autoriser() {
                return Resultat::Refusee;
            }
            self.tentatives.fetch_add(1, Relaxed);
            let (code, minimum) = self.appeler(question);
            self.disjoncteur.signaler(!passagere(code));
            if code == 200 {
                return Resultat::Reussie;
            }
            if !passagere(code) || essai >= self.essais {
                break;
            }
            thread::sleep(minimum.max(plein.min(ATTENTE_MAXIMALE).mul_f64(0.5 + hasard() / 2.0)));
            plein = plein.saturating_mul(2);
        }
        Resultat::Echouee
    }
}

fn reglage(nom: &str, defaut: u64) -> u64 {
    env::var(nom).ok().and_then(|v| v.parse().ok()).unwrap_or(defaut)
}

fn main() -> ExitCode {
    let arguments: Vec<String> = env::args().skip(1).collect();
    let nombre = match arguments.as_slice() {
        [texte] => texte.parse::<usize>().unwrap_or(0),
        _ => 0,
    };
    let base = env::var("LLM_BASE_URL").unwrap_or_default();
    if base.is_empty() || nombre == 0 {
        eprintln!("erreur : usage : LLM_BASE_URL=http://hôte/v1 client nombre");
        return ExitCode::from(2);
    }
    let ms = |nom, defaut| Duration::from_millis(reglage(nom, defaut));
    let client = Client {
        agent: ureq::Agent::config_builder()
            .timeout_global(Some(ms("DELAI_MS", 10000)))
            .http_status_as_error(false)
            .build()
            .into(),
        adresse: format!("{base}/chat/completions"),
        modele: env::var("LLM_MODEL").unwrap_or_else(|_| "faux-llm-1".into()),
        cle: env::var("LLM_API_KEY").ok().filter(|c| !c.is_empty()),
        essais: reglage("ESSAIS", 3) as u32,
        attente: ms("ATTENTE_MS", 100),
        disjoncteur: Disjoncteur {
            seuil: reglage("SEUIL", 5) as usize,
            repos: ms("REPOS_MS", 1000),
            etat: Mutex::new(Etat::Ferme { echecs: 0 }),
        },
        tentatives: AtomicUsize::new(0),
    };
    let (suivant, debut, intervalle) = (AtomicUsize::new(0), Instant::now(), ms("INTERVALLE_MS", 0));
    let bilan = [const { AtomicUsize::new(0) }; 3];
    // Une portée de threads garantit leur fin avant la suite : ils peuvent donc emprunter « client » sans copie.
    thread::scope(|portee| {
        for _ in 0..reglage("CONCURRENCE", 4) {
            portee.spawn(|| {
                loop {
                    let rang = suivant.fetch_add(1, Relaxed);
                    if rang >= nombre {
                        break;
                    }
                    thread::sleep((debut + intervalle * rang as u32).saturating_duration_since(Instant::now()));
                    bilan[client.demander(&format!("requête {}", rang + 1)) as usize].fetch_add(1, Relaxed);
                }
            });
        }
    });
    let [reussies, echouees, refusees] = bilan.map(AtomicUsize::into_inner);
    let tentatives = client.tentatives.into_inner();
    println!("reussies={reussies} echouees={echouees} refusees={refusees} tentatives={tentatives}");
    ExitCode::from(u8::from(reussies != nombre))
}
