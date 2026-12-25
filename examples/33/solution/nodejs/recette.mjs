// La recette d'un projet : chaque exigence a-t-elle une preuve, récente, mesurée sur la version que l'on livre ?
// Lit le dossier en JSON sur l'entrée standard. Rend une ligne par exigence, menace et décision, puis le verdict.
import { readFileSync } from "node:fs";

const GRAVE = 15;                                              // Vraisemblance x gravité : au-delà, personne ne peut accepter seul.
class Refus extends Error {}

const texte = (v) => typeof v === "string" && v !== "";
const texteOuRien = (v) => v === null || typeof v === "string";
const entier = (bas, haut) => (v) => Number.isSafeInteger(v) && v >= bas && v <= haut;
const parmi = (...choix) => (v) => choix.includes(v);
const liste = (juste) => (v) => Array.isArray(v) && v.every(juste);
const objet = (v) => typeof v === "object" && v !== null && !Array.isArray(v);

// Le nombre de jours depuis 1970, ou NaN. Date accepte le 30 février et le change en 2 mars : on compare avec ce qui a été écrit.
function jour(v) {
  if (typeof v !== "string" || !/^\d{4}-\d{2}-\d{2}$/.test(v) || v.startsWith("0000")) return NaN;
  const d = new Date(v + "T00:00:00Z");
  return !Number.isNaN(d.getTime()) && d.toISOString().startsWith(v) ? d.getTime() / 86400000 : NaN;
}
const date = (v) => !Number.isNaN(jour(v));

const REGLES = {
  "": { commit: texte, jour: date, validite_jours: entier(0, 3650) },
  preuves: { id: texte, commit: texte, jour: date, calcul: parmi("p50", "p95", "max", "min", "somme", "part"), valeurs: (v) => liste(entier(0, 1e12))(v) && v.length > 0 },
  exigences: { id: texte, bloquante: (v) => typeof v === "boolean", sens: parmi("max", "min"), seuil: entier(0, 1e15), preuve: texteOuRien },
  menaces: { id: texte, vraisemblance: entier(1, 5), gravite: entier(1, 5), exigence: texteOuRien, acceptee_par: texteOuRien },
  decisions: { id: texte, ecartes: liste(texte), exigences: liste(texte) },
};
const CITE = { preuves: () => [], exigences: (o) => [o.preuve], menaces: (o) => [o.exigence], decisions: (o) => o.exigences };

// Le premier défaut arrête tout : un dossier mal rempli ne reçoit pas de note.
function controler(dossier) {
  const champs = (o, regles, ou) => {
    if (!objet(o)) throw new Refus(`champ invalide : ${ou.slice(0, -1)}`);
    for (const [nom, juste] of Object.entries(regles)) if (!Object.hasOwn(o, nom) || !juste(o[nom])) throw new Refus(`champ invalide : ${ou}${nom}`);
  };
  if (!objet(dossier)) throw new Refus("illisible");
  champs(dossier, REGLES[""], "");
  const connus = {};
  for (const nom of ["preuves", "exigences", "menaces", "decisions"]) {
    if (!Array.isArray(dossier[nom])) throw new Refus(`champ invalide : ${nom}`);
    connus[nom] = new Map();
    dossier[nom].forEach((o, i) => {
      champs(o, REGLES[nom], `${nom}[${i}].`);
      if (connus[nom].has(o.id)) throw new Refus(`double : ${o.id}`);
      for (const cible of CITE[nom](o)) if (cible !== null && !connus[nom === "exigences" ? "preuves" : "exigences"].has(cible)) throw new Refus(`inconnu : ${cible}`);
      connus[nom].set(o.id, o);
    });
  }
  if (!dossier.exigences.length) throw new Refus("aucune exigence");
  return connus;
}

function mesurer(calcul, valeurs) {
  const v = valeurs.toSorted((a, b) => a - b), n = v.length;   // Sans comparateur, sort range 10 avant 9.
  if (calcul === "somme") return v.reduce((a, b) => a + b, 0);
  if (calcul === "part") return Math.floor((1000 * v.filter((x) => x > 0).length) / n);
  return v[{ min: 1, max: n, p50: Math.ceil(n / 2), p95: Math.ceil((95 * n) / 100) }[calcul] - 1];
}

// L'état d'une exigence, la mesure, et la raison. L'ordre compte : une preuve périmée n'est pas lue.
function juger(e, dossier, preuves) {
  if (e.preuve === null) return ["sans preuve", null, "aucune preuve"];
  const p = preuves.get(e.preuve);
  if (p.commit !== dossier.commit) return ["périmée", null, `mesurée sur ${p.commit}`];
  const age = jour(dossier.jour) - jour(p.jour);
  if (age < 0) return ["périmée", null, "datée du futur"];
  if (age > dossier.validite_jours) return ["périmée", null, `mesurée il y a ${age} jours`];
  if (p.calcul === "p95" && p.valeurs.length < 20) return ["sans preuve", null, `20 mesures au moins, ${p.valeurs.length} reçues`];
  const m = mesurer(p.calcul, p.valeurs), max = e.sens === "max";
  return [(max ? m <= e.seuil : m >= e.seuil) ? "tenue" : "manquée", m, `attendu : ${e.seuil} au ${max ? "plus" : "moins"}`];
}

function recevoir(dossier) {
  const connus = controler(dossier), lignes = [], reste = [], etats = new Map();
  let refus = false, ouvertes = 0;
  const noter = (genre, id, bon, suite) => {
    lignes.push({ [genre]: id, ...suite });
    if (!bon) reste.push(id);
  };
  for (const e of dossier.exigences) {
    const [etat, mesure, raison] = juger(e, dossier, connus.preuves);
    etats.set(e.id, etat);
    refus ||= etat === "manquée" && e.bloquante;
    noter("exigence", e.id, etat === "tenue", { etat, mesure, raison });
  }
  for (const m of dossier.menaces) {
    const risque = m.vraisemblance * m.gravite;
    const etat = etats.get(m.exigence) === "tenue" ? "couverte" : m.acceptee_par && risque < GRAVE ? "acceptée" : "ouverte";
    ouvertes += etat === "ouverte" ? 1 : 0;
    refus ||= etat === "ouverte" && risque >= GRAVE;
    noter("menace", m.id, etat !== "ouverte", { risque, etat });
  }
  for (const d of dossier.decisions) {
    const etat = !d.ecartes.length ? "sans alternative" : d.exigences.length && d.exigences.every((x) => etats.get(x) === "tenue") ? "étayée" : "à revoir";
    noter("decision", d.id, etat === "étayée", { etat });
  }
  lignes.push({ verdict: refus ? "refusé" : reste.length ? "à compléter" : "recevable", tenues: [...etats.values()].filter((x) => x === "tenue").length, exigences: etats.size, ouvertes, reste });
  return lignes;
}

let lignes;
try {
  lignes = recevoir(JSON.parse(new TextDecoder("utf-8", { fatal: true }).decode(readFileSync(0))));
} catch (e) {
  if (!(e instanceof Refus || e instanceof SyntaxError || e instanceof RangeError || e instanceof TypeError)) throw e;
  lignes = [{ erreur: e instanceof Refus ? e.message : "illisible" }];
}
process.stdout.write(lignes.map((l) => JSON.stringify(l) + "\n").join(""));
const derniere = lignes.at(-1);
process.exitCode = derniere.erreur ? 2 : derniere.verdict === "recevable" ? 0 : 1;
