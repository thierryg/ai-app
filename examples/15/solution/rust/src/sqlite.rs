//! Le strict nécessaire pour parler à SQLite. Rust appelle directement la bibliothèque C du système.
//! Tout le code « unsafe » est ici : le reste du programme n'en voit rien. En production, préférez la bibliothèque rusqlite.
use std::ffi::{CStr, CString, c_char, c_int, c_void};
use std::ptr;

#[repr(C)]
struct Sqlite3 { _prive: [u8; 0] }
#[repr(C)]
struct Requete { _prive: [u8; 0] }

#[link(name = "sqlite3")]
unsafe extern "C" {
    fn sqlite3_open(nom: *const c_char, base: *mut *mut Sqlite3) -> c_int;
    fn sqlite3_close(base: *mut Sqlite3) -> c_int;
    fn sqlite3_errmsg(base: *mut Sqlite3) -> *const c_char;
    fn sqlite3_exec(base: *mut Sqlite3, sql: *const c_char, rappel: *const c_void, a: *mut c_void, erreur: *mut *mut c_char) -> c_int;
    fn sqlite3_prepare_v2(base: *mut Sqlite3, sql: *const c_char, longueur: c_int, r: *mut *mut Requete, suite: *mut *const c_char) -> c_int;
    fn sqlite3_bind_text(r: *mut Requete, n: c_int, texte: *const c_char, longueur: c_int, liberer: isize) -> c_int;
    fn sqlite3_bind_int64(r: *mut Requete, n: c_int, valeur: i64) -> c_int;
    fn sqlite3_step(r: *mut Requete) -> c_int;
    fn sqlite3_finalize(r: *mut Requete) -> c_int;
    fn sqlite3_changes(base: *mut Sqlite3) -> c_int;
    fn sqlite3_column_count(r: *mut Requete) -> c_int;
    fn sqlite3_column_type(r: *mut Requete, n: c_int) -> c_int;
    fn sqlite3_column_int64(r: *mut Requete, n: c_int) -> i64;
    fn sqlite3_column_text(r: *mut Requete, n: c_int) -> *const u8;
    fn sqlite3_column_bytes(r: *mut Requete, n: c_int) -> c_int;
}

const LIGNE: c_int = 100;
const FINI: c_int = 101;
const TRANSITOIRE: isize = -1;       // SQLITE_TRANSIENT : SQLite recopie le texte, qui peut donc disparaître ensuite.

#[derive(Debug)]
pub struct Erreur(pub String);

#[derive(Clone, PartialEq)]
pub enum Valeur { Texte(String), Entier(i64), Nul }

impl Valeur {
    pub fn texte(&self) -> &str { if let Valeur::Texte(t) = self { t } else { "" } }
    pub fn entier(&self) -> i64 { if let Valeur::Entier(n) = self { *n } else { 0 } }
}
impl From<&str> for Valeur { fn from(t: &str) -> Self { Valeur::Texte(t.into()) } }
impl From<i64> for Valeur { fn from(n: i64) -> Self { Valeur::Entier(n) } }

pub struct Base(*mut Sqlite3);

/// Une requête préparée. Drop la libère, même quand une erreur fait sortir plus tôt.
struct Preparee(*mut Requete);
impl Drop for Preparee {
    fn drop(&mut self) {
        // SAFETY : le pointeur vient de sqlite3_prepare_v2 et n'est libéré qu'ici.
        unsafe { sqlite3_finalize(self.0) };
    }
}

impl Drop for Base {
    fn drop(&mut self) {
        // SAFETY : toutes les requêtes préparées sont déjà libérées, elles ne vivent que dans « demander ».
        unsafe { sqlite3_close(self.0) };
    }
}

fn en_c(texte: &str) -> Result<CString, Erreur> {
    CString::new(texte).map_err(|_| Erreur("octet nul dans un texte SQL".into()))
}

impl Base {
    pub fn ouvrir(chemin: &str) -> Result<Self, Erreur> {
        let nom = en_c(chemin)?;
        let mut base = Base(ptr::null_mut());
        // SAFETY : « nom » vit jusqu'à la fin de l'appel, et « base.0 » reçoit un pointeur même en cas d'échec.
        if unsafe { sqlite3_open(nom.as_ptr(), &mut base.0) } == 0 { Ok(base) } else { Err(base.erreur()) }
    }

    fn erreur(&self) -> Erreur {
        // SAFETY : SQLite rend toujours un texte valide, terminé par un octet nul. On le recopie aussitôt.
        Erreur(unsafe { CStr::from_ptr(sqlite3_errmsg(self.0)) }.to_string_lossy().into_owned())
    }

    /// Plusieurs instructions, sans paramètre ni résultat.
    pub fn script(&self, sql: &str) -> Result<(), Erreur> {
        let sql = en_c(sql)?;
        // SAFETY : aucun rappel n'est donné, les deux derniers pointeurs peuvent être nuls.
        if unsafe { sqlite3_exec(self.0, sql.as_ptr(), ptr::null(), ptr::null_mut(), ptr::null_mut()) } == 0 { Ok(()) } else { Err(self.erreur()) }
    }

    /// Toutes les lignes. Les paramètres ne passent jamais dans le texte SQL.
    pub fn demander(&self, sql: &str, parametres: &[Valeur]) -> Result<Vec<Vec<Valeur>>, Erreur> {
        let sql = en_c(sql)?;
        let mut r = Preparee(ptr::null_mut());
        // SAFETY : chaque pointeur transmis reste valide pendant l'appel. Les textes sont recopiés par SQLite, ou par nous.
        unsafe {
            if sqlite3_prepare_v2(self.0, sql.as_ptr(), -1, &mut r.0, ptr::null_mut()) != 0 {
                return Err(self.erreur());
            }
            for (n, valeur) in (1..).zip(parametres) {
                match valeur {
                    Valeur::Texte(t) => sqlite3_bind_text(r.0, n, t.as_ptr().cast(), t.len() as c_int, TRANSITOIRE),
                    Valeur::Entier(e) => sqlite3_bind_int64(r.0, n, *e),
                    Valeur::Nul => 0,
                };
            }
            let mut lignes = Vec::new();
            loop {
                match sqlite3_step(r.0) {
                    FINI => return Ok(lignes),
                    LIGNE => lignes.push((0..sqlite3_column_count(r.0)).map(|n| match sqlite3_column_type(r.0, n) {
                        1 => Valeur::Entier(sqlite3_column_int64(r.0, n)),
                        3 => {
                            let debut = sqlite3_column_text(r.0, n);
                            let octets = std::slice::from_raw_parts(debut, sqlite3_column_bytes(r.0, n) as usize);
                            Valeur::Texte(String::from_utf8_lossy(octets).into_owned())
                        }
                        _ => Valeur::Nul,
                    }).collect()),
                    _ => return Err(self.erreur()),
                }
            }
        }
    }

    /// Une instruction, et le nombre de lignes touchées.
    pub fn changer(&self, sql: &str, parametres: &[Valeur]) -> Result<i64, Erreur> {
        self.demander(sql, parametres)?;
        // SAFETY : la base est ouverte tant que « self » existe.
        Ok(unsafe { sqlite3_changes(self.0) }.into())
    }

    /// Tout, ou rien.
    pub fn transaction<T, E: From<Erreur>>(&self, travail: impl FnOnce() -> Result<T, E>) -> Result<T, E> {
        self.script("BEGIN IMMEDIATE")?;
        let resultat = travail();
        self.script(if resultat.is_ok() { "COMMIT" } else { "ROLLBACK" })?;
        resultat
    }
}
