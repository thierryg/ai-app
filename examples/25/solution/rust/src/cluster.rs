//! L'API du cluster : quatre gestes, et trois issues possibles.
use serde_json::{Value, json};
use std::time::Duration;
use ureq::http::Request;

pub const ETIQUETTE: &str = "cursus/application";

#[derive(PartialEq, Eq, PartialOrd, Ord, Clone, Copy, Debug)]
pub enum Sorte { ConfigMap, Service, Deployment } // Dans l'ordre où on les applique : « Ord » le suit.

impl Sorte {
    pub const TOUTES: [Sorte; 3] = [Sorte::ConfigMap, Sorte::Service, Sorte::Deployment];

    pub fn nom(self) -> &'static str {
        match self { Sorte::ConfigMap => "ConfigMap", Sorte::Service => "Service", Sorte::Deployment => "Deployment" }
    }
    pub fn version(self) -> &'static str {
        if self == Sorte::Deployment { "apps/v1" } else { "v1" }
    }
    fn chemin(self) -> (&'static str, &'static str) {
        match self {
            Sorte::ConfigMap => ("/api/v1", "configmaps"),
            Sorte::Service => ("/api/v1", "services"),
            Sorte::Deployment => ("/apis/apps/v1", "deployments"),
        }
    }
}

pub enum Panne {
    Refus(u16),     // Le cluster a répondu, et il a dit non.
    Reseau(String), // Il n'a pas répondu, ou pas en JSON.
}

pub struct Cluster { base: String, pub espace: String, agent: ureq::Agent }

/// Le texte rangé à cet endroit, ou une chaîne vide.
pub fn texte<'a>(o: &'a Value, genre: &str, cle: &str) -> &'a str {
    let m = &o["metadata"];
    (if genre.is_empty() { &m[cle] } else { &m[genre][cle] }).as_str().unwrap_or("")
}

impl Cluster {
    pub fn new(base: &str, espace: String) -> Self {
        let agent = ureq::Agent::config_builder()
            .http_status_as_error(false)
            .allow_non_standard_methods(true) // DELETE avec un corps : rare, permis, et Kubernetes l'attend.
            .timeout_global(Some(Duration::from_secs(10)))
            .build()
            .into();
        Self { base: base.trim_end_matches('/').into(), espace, agent }
    }

    fn appeler(&self, methode: &str, sorte: Sorte, nom: &str, question: &str, corps: Option<&Value>, genre: &str) -> Result<Option<Value>, Panne> {
        let reseau = |e: ureq::Error| Panne::Reseau(e.to_string());
        let (groupe, pluriel) = sorte.chemin();
        let barre = if nom.is_empty() { "" } else { "/" };
        let url = format!("{}{groupe}/namespaces/{}/{pluriel}{barre}{nom}{question}", self.base, self.espace);
        let requete = Request::builder().method(methode).uri(url).header("Content-Type", genre);
        let mut r = match corps {
            Some(c) => requete.body(c.to_string()).map_err(ureq::Error::from).and_then(|r| self.agent.run(r)),
            None => requete.body(()).map_err(ureq::Error::from).and_then(|r| self.agent.run(r)),
        }
        .map_err(reseau)?;
        match r.status().as_u16() {
            404 if methode != "PATCH" => Ok(None),
            code @ 300.. => Err(Panne::Refus(code)),
            _ => r.body_mut().read_json().map(Some).map_err(reseau),
        }
    }

    pub fn lire(&self, sorte: Sorte, nom: &str) -> Result<Option<Value>, Panne> {
        self.appeler("GET", sorte, nom, "", None, "application/json")
    }

    pub fn les_notres(&self, sorte: Sorte, application: &str) -> Result<Vec<Value>, Panne> {
        let question = format!("?labelSelector={}%3D{application}", ETIQUETTE.replace('/', "%2F"));
        let mut liste = self.appeler("GET", sorte, "", &question, None, "application/json")?.unwrap_or_default();
        let mut objets = match liste["items"].take() { Value::Array(o) => o, _ => vec![] };
        objets.sort_by(|a, b| texte(a, "", "name").cmp(texte(b, "", "name")));
        Ok(objets)
    }

    /// « Server-side apply » : le serveur retient quels champs sont à nous, et retire ceux que nous ne demandons plus.
    pub fn appliquer(&self, sorte: Sorte, objet: &Value) -> Result<Value, Panne> {
        let rendu = self.appeler("PATCH", sorte, texte(objet, "", "name"), "?fieldManager=cursus&force=true", Some(objet), "application/apply-patch+yaml")?;
        Ok(rendu.unwrap_or_default())
    }

    /// Seulement CET objet : s'il a été recréé entre-temps sous le même nom, son uid a changé.
    pub fn supprimer(&self, sorte: Sorte, objet: &Value) -> Result<(), Panne> {
        let options = json!({"kind": "DeleteOptions", "apiVersion": "v1", "propagationPolicy": "Background", "preconditions": {"uid": texte(objet, "", "uid")}});
        self.appeler("DELETE", sorte, texte(objet, "", "name"), "", Some(&options), "application/json").map(|_| ())
    }
}
