//! Ce qui ne doit pas sortir : les secrets, les images, les liens vers ailleurs.
use serde_json::Value;

pub struct Filtre {
    pub secrets: Vec<String>,                 // Du plus long au plus court : un secret peut en contenir un autre.
    pub hotes: Vec<String>,
}

fn barre(c: char) -> bool {
    c == '/' || c == '\\'
}

/// Un lien commence ici ? Rend la longueur de son début : « https:// », « //», « https: »…
fn debut_de_lien(reste: &str) -> Option<usize> {
    let schema = ["https:", "http:"].iter().find(|s| reste.get(..s.len()).is_some_and(|d| d.eq_ignore_ascii_case(s))).map_or(0, |s| s.len());
    let barres = reste[schema..].chars().take_while(|c| barre(*c)).count();
    (schema > 0 || barres >= 2).then_some(schema + barres)
}

/// Une image se charge toute seule : devant un crochet, on retire tous les « ! ».
fn ajouter(sortie: &mut String, morceau: &str) {
    if morceau.starts_with('[') {
        sortie.truncate(sortie.trim_end_matches('!').len());
    }
    *sortie += morceau;
}

impl Filtre {
    pub fn masquer_texte(&self, texte: &str) -> String {
        self.secrets.iter().fold(texte.to_string(), |t, s| t.replace(s.as_str(), "[secret]"))
    }

    /// Aucun secret ne traverse la garde. L'agent ne peut pas répéter ce qu'il n'a jamais lu.
    pub fn masquer(&self, x: Value) -> Value {
        match x {
            Value::String(t) => self.masquer_texte(&t).into(),
            Value::Array(v) => v.into_iter().map(|y| self.masquer(y)).collect(),
            Value::Object(o) => o.into_iter().map(|(k, v)| (self.masquer_texte(&k), self.masquer(v))).collect(),
            autre => autre,
        }
    }

    /// Un lien ne garde que son chemin, et seulement chez nous.
    fn lien(&self, adresse: &str) -> String {
        let propre = adresse.split(['?', '#']).next().unwrap_or("").replace('\\', "/");
        let (hote, chemin) = propre.split_once('/').unwrap_or((&propre, ""));
        let hote = hote.to_ascii_lowercase();
        if self.hotes.contains(&hote) { format!("https://{hote}/{chemin}") } else { "[lien retiré]".into() }
    }

    pub fn nettoyer(&self, texte: &str) -> String {
        let masque = self.masquer_texte(texte);
        let (mut reste, mut sortie) = (masque.as_str(), String::new());
        while let Some(c) = reste.chars().next() {
            if let Some(n) = debut_de_lien(reste) {
                let fin = reste[n..].find(|c: char| " \t\r\n\x0c\x0b<>\"'`()[]{}|".contains(c)).map_or(reste.len(), |i| n + i);
                let lien = self.lien(&reste[n..fin]);
                ajouter(&mut sortie, &lien);
                reste = &reste[fin..];
            } else {
                ajouter(&mut sortie, &reste[..c.len_utf8()]);
                reste = &reste[c.len_utf8()..];
            }
        }
        sortie
    }
}
