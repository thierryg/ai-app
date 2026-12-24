//! Un serveur HTTP/1.1 minimal : un fil par connexion, une demande par connexion. En production, placez-le derrière un vrai serveur.
use std::collections::HashMap;
use std::io::{self, BufRead, BufReader, Read, Write};
use std::net::{Shutdown, TcpListener, TcpStream};
use std::sync::Arc;
use std::thread;
use std::time::Duration;

pub struct Requete {
    pub methode: String,
    pub chemin: String,
    entetes: HashMap<String, String>,         // Noms en minuscules : la casse ne compte pas.
    pub corps: Option<Vec<u8>>,               // None : absent, trop grand, ou sans longueur annoncée.
    prise: TcpStream,
}

fn raison(code: u16) -> &'static str {
    match code {
        200 => "OK", 202 => "Accepted", 304 => "Not Modified", 400 => "Bad Request", 401 => "Unauthorized", 402 => "Payment Required", 403 => "Forbidden",
        404 => "Not Found", 409 => "Conflict", 410 => "Gone", 413 => "Content Too Large", 422 => "Unprocessable Content", 429 => "Too Many Requests",
        502 => "Bad Gateway", 503 => "Service Unavailable", _ => "Unknown",
    }
}

impl Requete {
    fn lire(prise: TcpStream, corps_max: usize) -> io::Result<Self> {
        let mut flux = BufReader::new(prise.try_clone()?);
        let mut lignes = Vec::new();
        let mut lus = 0;
        loop {
            let mut ligne = String::new();
            lus += flux.by_ref().take(32_768).read_line(&mut ligne)?;
            if ligne.is_empty() || lus > 32_768 {
                return Err(io::ErrorKind::InvalidData.into());
            }
            if ligne.trim_end().is_empty() {
                break;
            }
            lignes.push(ligne);
        }
        let mut premiere = lignes.first().ok_or(io::ErrorKind::InvalidData)?.split_whitespace().map(String::from);
        let (methode, chemin) = premiere.next().zip(premiere.next()).ok_or(io::ErrorKind::InvalidData)?;
        let entetes: HashMap<_, _> = lignes[1..].iter().filter_map(|l| l.split_once(':')).map(|(n, v)| (n.to_ascii_lowercase(), v.trim().to_string())).collect();
        if entetes.contains_key("expect") {
            (&prise).write_all(b"HTTP/1.1 100 Continue\r\n\r\n")?;
        }
        let corps = match entetes.get("content-length").and_then(|n| n.parse::<usize>().ok()).filter(|n| *n <= corps_max) {
            Some(n) => {
                let mut octets = vec![0; n];
                flux.read_exact(&mut octets)?;
                Some(octets)
            }
            None => None,
        };
        Ok(Requete { methode, chemin, entetes, corps, prise })
    }

    pub fn entete(&self, nom: &str) -> &str {
        self.entetes.get(nom).map_or("", String::as_str)
    }

    pub fn envoyer(&self, octets: &[u8]) -> io::Result<()> {
        (&self.prise).write_all(octets)       // Une erreur ici : le client est parti.
    }

    pub fn repondre(&self, code: u16, contenu: &[u8], genre: &str, autres: &[(&str, String)]) -> io::Result<()> {
        let autres: String = autres.iter().map(|(nom, valeur)| format!("{nom}: {valeur}\r\n")).collect();
        self.envoyer(format!("HTTP/1.1 {code} {}\r\nContent-Type: {genre}\r\nContent-Length: {}\r\nConnection: close\r\n{autres}\r\n", raison(code), contenu.len()).as_bytes())?;
        self.envoyer(contenu)
    }

    /// Commence une réponse dont on ne connaît pas la taille : la fermeture de la connexion en marquera la fin.
    pub fn commencer_flux(&self, autres: &[(&str, String)]) -> io::Result<()> {
        let autres: String = autres.iter().map(|(nom, valeur)| format!("{nom}: {valeur}\r\n")).collect();
        self.envoyer(format!("HTTP/1.1 200 OK\r\nContent-Type: text/event-stream\r\nCache-Control: no-store\r\nConnection: close\r\n{autres}\r\n").as_bytes())
    }
}

impl Drop for Requete {
    /// Fermer avec des octets non lus ferait perdre la réponse au client : on finit de lire, dans une limite raisonnable.
    fn drop(&mut self) {
        let _ = self.prise.shutdown(Shutdown::Write);
        let _ = self.prise.set_read_timeout(Some(Duration::from_secs(1)));
        let _ = io::copy(&mut (&self.prise).take(8 << 20), &mut io::sink());
    }
}

pub fn servir<S: Send + Sync + 'static>(ecoute: TcpListener, corps_max: usize, service: Arc<S>, traiter: fn(&Arc<S>, Requete) -> io::Result<()>) {
    for prise in ecoute.incoming().flatten() {
        let service = Arc::clone(&service);
        thread::spawn(move || {
            let regler = || {
                prise.set_nodelay(true)?;     // Un mot du modèle part tout de suite, sans attendre le suivant.
                prise.set_write_timeout(Some(Duration::from_secs(30)))?;
                prise.set_read_timeout(Some(Duration::from_secs(30)))
            };
            // Une erreur d'entrée-sortie veut dire que le client est parti : il n'y a plus personne à qui répondre.
            let _ = regler().and_then(|()| Requete::lire(prise, corps_max)).and_then(|r| traiter(&service, r));
        });
    }
}
