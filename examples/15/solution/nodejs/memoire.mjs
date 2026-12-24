// La mémoire d'un agent dans un fichier SQLite, avec le module intégré à Node.js : aucune dépendance.
import { DatabaseSync } from "node:sqlite";
import { createInterface } from "node:readline";

const TABLES = ["messages", "resumes", "faits", "etapes"];
class Refus extends Error {}
class Invalide extends Error {}

const base = new DatabaseSync(process.argv[2]);
base.exec(`
PRAGMA journal_mode = WAL; PRAGMA synchronous = FULL; PRAGMA secure_delete = ON;
CREATE TABLE IF NOT EXISTS messages (utilisateur TEXT, fil TEXT, numero INTEGER, role TEXT, texte TEXT, jour INTEGER, PRIMARY KEY (utilisateur, fil, numero));
CREATE TABLE IF NOT EXISTS resumes  (utilisateur TEXT, fil TEXT, jusqua INTEGER, texte TEXT, PRIMARY KEY (utilisateur, fil));
CREATE TABLE IF NOT EXISTS faits    (utilisateur TEXT, sujet TEXT, valeur TEXT, source TEXT, debut INTEGER, fin INTEGER, PRIMARY KEY (utilisateur, sujet, debut));
CREATE TABLE IF NOT EXISTS etapes   (utilisateur TEXT, mission TEXT, numero INTEGER, appel TEXT, resultat TEXT, PRIMARY KEY (utilisateur, mission, numero));`);

const lire = (sql, ...valeurs) => base.prepare(sql).get(...valeurs);
const tout = (sql, ...valeurs) => base.prepare(sql).all(...valeurs);
const changer = (sql, ...valeurs) => Number(base.prepare(sql).run(...valeurs).changes);

// Tout, ou rien.
function transaction(travail) {
  base.exec("BEGIN IMMEDIATE");
  try {
    const resultat = travail();
    base.exec("COMMIT");
    return resultat;
  } catch (erreur) {
    base.exec("ROLLBACK");
    throw erreur;
  }
}

// JavaScript rend « undefined » pour un champ absent. On le refuse avant toute écriture.
function champs(demande, ...noms) {
  return noms.map((nom) => {
    if (demande[nom] === undefined || demande[nom] === null) throw new Invalide(nom);
    return demande[nom];
  });
}

const octets = (texte) => Buffer.byteLength(texte, "utf8");

// Un objet JSON dont les clés sont triées : deux appels égaux donnent le même texte.
function canonique(valeur) {
  if (Array.isArray(valeur)) return `[${valeur.map(canonique).join(",")}]`;
  if (valeur && typeof valeur === "object") return `{${Object.keys(valeur).sort().map((c) => `${JSON.stringify(c)}:${canonique(valeur[c])}`).join(",")}}`;
  return JSON.stringify(valeur);
}

// Les mots d'au moins quatre octets. Les lettres accentuées comptent ; seules les majuscules sans accent sont réduites.
function mots(texte) {
  const trouves = texte.replace(/[A-Z]/g, (l) => l.toLowerCase()).match(/[a-z0-9\u0080-\u{10ffff}]+/gu) ?? [];
  return new Set(trouves.filter((m) => octets(m) >= 4));
}

const OPERATIONS = {
  ecrire(d) {
    const [qui, fil, role, texte, jour] = champs(d, "utilisateur", "fil", "role", "texte", "jour");
    return transaction(() => {
      const suivant = lire("SELECT coalesce(max(numero), 0) + 1 AS n FROM messages WHERE utilisateur = ? AND fil = ?", qui, fil).n;
      const resume = lire("SELECT jusqua FROM resumes WHERE utilisateur = ? AND fil = ?", qui, fil);
      const numero = Math.max(suivant, (resume?.jusqua ?? 0) + 1);
      changer("INSERT INTO messages VALUES (?, ?, ?, ?, ?, ?)", qui, fil, numero, role, texte, jour);
      return { numero };
    });
  },

  resumer(d) {
    changer("INSERT INTO resumes VALUES (?, ?, ?, ?) ON CONFLICT DO UPDATE SET jusqua = excluded.jusqua, texte = excluded.texte",
      ...champs(d, "utilisateur", "fil", "jusqua", "texte"));
    return { resume: true };
  },

  contexte(d) {
    const [qui, fil, limite] = champs(d, "utilisateur", "fil", "octets");
    const resume = lire("SELECT jusqua, texte FROM resumes WHERE utilisateur = ? AND fil = ?", qui, fil) ?? { jusqua: 0, texte: "" };
    const lignes = tout("SELECT numero, role, texte FROM messages WHERE utilisateur = ? AND fil = ? AND numero > ? ORDER BY numero DESC", qui, fil, resume.jusqua);
    if (!lignes.length && !resume.texte) throw new Refus("fil inconnu");
    let place = limite - octets(resume.texte);
    const messages = [];
    for (const ligne of lignes) {
      place -= octets(ligne.texte);
      if (place < 0) break;
      messages.unshift(ligne);
    }
    return { resume: resume.texte, messages, laisses: lignes.length - messages.length };
  },

  retenir(d) {
    const [qui, sujet, valeur, source, jour] = champs(d, "utilisateur", "sujet", "valeur", "source", "jour");
    return transaction(() => {
      const avant = lire("SELECT debut, valeur, source FROM faits WHERE utilisateur = ? AND sujet = ? AND debut <= ? ORDER BY debut DESC LIMIT 1", qui, sujet, jour);
      const apres = lire("SELECT min(debut) AS d FROM faits WHERE utilisateur = ? AND sujet = ? AND debut > ?", qui, sujet, jour).d;
      if (avant?.valeur === valeur) return { effet: "deja su" };
      if (avant?.source === "utilisateur" && source !== "utilisateur") return { effet: "refuse" };
      if (avant) changer("UPDATE faits SET fin = ? WHERE utilisateur = ? AND sujet = ? AND debut = ?", jour, qui, sujet, avant.debut);
      changer("INSERT INTO faits VALUES (?, ?, ?, ?, ?, ?) ON CONFLICT DO UPDATE SET valeur = excluded.valeur, source = excluded.source, fin = excluded.fin",
        qui, sujet, valeur, source, jour, apres);
      return { effet: avant ? "remplace" : "nouveau" };
    });
  },

  rappeler(d) {
    const [qui, question, jour, limite] = champs(d, "utilisateur", "question", "jour", "limite");
    const cherches = mots(question);
    const trouves = tout("SELECT sujet, valeur, source, debut AS depuis FROM faits WHERE utilisateur = ? AND debut <= ? AND (fin IS NULL OR fin > ?)", qui, jour, jour)
      .map((fait) => ({ fait, communs: mots(`${fait.sujet} ${fait.valeur}`).intersection(cherches).size }))
      .filter((t) => t.communs > 0)
      .sort((a, b) => b.communs - a.communs || b.fait.depuis - a.fait.depuis || (a.fait.sujet < b.fait.sujet ? -1 : 1));
    return { souvenirs: trouves.slice(0, limite).map((t) => t.fait) };
  },

  async mission(d) {
    const [qui, mission, etapes] = champs(d, "utilisateur", "mission", "etapes");
    const resultats = [];
    let executees = 0, reprises = 0;
    for (const [i, etape] of etapes.entries()) {
      const numero = i + 1, appel = canonique(etape);
      const connue = lire("SELECT appel, resultat FROM etapes WHERE utilisateur = ? AND mission = ? AND numero = ?", qui, mission, numero);
      if (connue && connue.appel !== appel) throw new Refus("cette mission existe déjà, avec d'autres étapes");
      if (connue?.resultat != null) {
        resultats.push(JSON.parse(connue.resultat));
        continue;
      }
      if (connue) reprises++;                                    // Douteuse : commencée, jamais confirmée.
      else changer("INSERT INTO etapes VALUES (?, ?, ?, ?, NULL)", qui, mission, numero, appel);
      const resultat = await appeler(etape, [qui, mission, numero].map(encodeURIComponent).join("/"));
      changer("UPDATE etapes SET resultat = ? WHERE utilisateur = ? AND mission = ? AND numero = ?", JSON.stringify(resultat), qui, mission, numero);
      executees++;
      resultats.push(resultat);
    }
    return { resultats, executees, reprises };
  },

  expirer(d) {
    const [jour, duree] = champs(d, "jour", "duree");
    return { oublies: changer("DELETE FROM messages WHERE jour < ?", jour - duree) };
  },

  effacer(d) {
    const [qui] = champs(d, "utilisateur");
    const effaces = transaction(() => Object.fromEntries(TABLES.map((t) => [t, changer(`DELETE FROM ${t} WHERE utilisateur = ?`, qui)])));
    return { effaces, complet: lire("PRAGMA wal_checkpoint(TRUNCATE)").busy === 0 };
  },
};

class Injoignable extends Error {}

async function appeler({ outil, arguments: donnees }, cle) {
  try {
    const reponse = await fetch(`${process.env.OUTILS_URL}/outils/${outil}`, {
      method: "POST", headers: { "Content-Type": "application/json", "Idempotency-Key": cle },
      body: JSON.stringify(donnees), signal: AbortSignal.timeout(30_000),
    });
    if (!reponse.ok) throw new Error(`code ${reponse.status}`);
    return await reponse.json();
  } catch (erreur) {
    throw new Injoignable("outil injoignable", { cause: erreur });
  }
}

async function traiter(ligne) {
  try {
    const demande = JSON.parse(ligne);
    const [op] = champs(demande, "op");
    return Object.hasOwn(OPERATIONS, op) ? await OPERATIONS[op](demande) : { erreur: "opération inconnue" };
  } catch (erreur) {
    if (erreur instanceof Refus || erreur instanceof Injoignable) return { erreur: erreur.message };
    if (erreur instanceof Invalide || erreur instanceof SyntaxError || erreur instanceof TypeError) return { erreur: "demande invalide" };
    throw erreur;
  }
}

for await (const ligne of createInterface({ input: process.stdin })) console.log(JSON.stringify(await traiter(ligne)));
