// Le service de prévision : une demande par ligne, une réponse par ligne, puis un bilan.
import { readFileSync } from "node:fs";
import { createInterface } from "node:readline";

const SEUIL = 90, HORIZON = 7, FENETRE = 8;
const ROLES = ["base", "journaux", "sauvegardes", "fichiers"];
const NOMS = ["utilise", "pente_1", "pente_7", "hausse_max", "ecrit_pct", "projection", ...ROLES.map((r) => `role_${r}`)];
const PROJECTION = NOMS.indexOf("projection");
const PLANCHER = 1e-4, ASSEZ = 200, PSI_ALERTE = 0.25, REFUS_ALERTE = 0.05;

class Refus extends Error {}

const estObjet = (v) => typeof v === "object" && v !== null && !Array.isArray(v);

function nombre(objet, cle, entier = false) {
  const v = objet[cle];
  if (typeof v !== "number" || !Number.isFinite(v) || (entier && !Number.isInteger(v))) throw new Refus("champ");
  return v;
}

// Du texte à une demande vérifiée. Le premier défaut trouvé est annoncé.
function lire(ligne) {
  let d;
  try {
    d = JSON.parse(ligne);
  } catch {
    throw new Refus("json");
  }
  if (!estObjet(d)) throw new Refus("json");
  if (typeof d.disque !== "string" || !d.disque || typeof d.role !== "string" || !Array.isArray(d.mesures) || !d.mesures.every(estObjet)) throw new Refus("champ");
  const capacite = nombre(d, "capacite_gio");
  const toutes = d.mesures.map((x) => ({ jour: nombre(x, "jour", true), utilise: nombre(x, "utilise_pct"), ecrit: nombre(x, "ecrit_gio") }));
  if (!ROLES.includes(d.role)) throw new Refus("role");
  if (toutes.length < FENETRE) throw new Refus("historique");
  const m = toutes.slice(-FENETRE);
  if (m.some((x, i) => i > 0 && x.jour !== m[i - 1].jour + 1)) throw new Refus("trou");
  if (capacite <= 0 || m.some((x) => x.utilise < 0 || x.utilise > 100 || x.ecrit < 0)) throw new Refus("valeur");
  if (m.every((x) => x.utilise <= 1)) throw new Refus("unite");
  return { disque: d.disque, role: d.role, capacite, m };
}

function variables({ role, capacite, m }) {
  const u = m.map((x) => x.utilise);
  const dernier = u.at(-1);
  const hausses = u.slice(1).map((v, i) => v - u[i]);
  const ecrit = ((m.slice(1).reduce((s, x) => s + x.ecrit, 0) / (FENETRE - 1)) * 100) / capacite;
  return [dernier, hausses.at(-1), (dernier - u[0]) / (FENETRE - 1), Math.max(...hausses), ecrit, dernier + HORIZON * ecrit, ...ROLES.map((r) => Number(r === role))];
}

function probabilite(modele, variables) {
  const x = variables.map(Math.fround); // scikit-learn compare des nombres de 32 bits.
  let somme = modele.depart;
  for (const a of modele.arbres) {
    let n = 0;
    while (a.variable[n] >= 0) n = x[a.variable[n]] <= a.seuil[n] ? a.gauche[n] : a.droite[n];
    somme += modele.pas * a.valeur[n];
  }
  return somme >= 0 ? 1 / (1 + Math.exp(-somme)) : Math.exp(somme) / (1 + Math.exp(somme));
}

function psi(attendu, compte) {
  const total = compte.reduce((a, b) => a + b, 0);
  return attendu.reduce((s, part, i) => {
    const a = Math.max(part, PLANCHER), r = Math.max(compte[i] / total, PLANCHER);
    return s + (r - a) * Math.log(r / a);
  }, 0);
}

function charger(chemin) {
  const modele = JSON.parse(readFileSync(chemin, "utf8"));
  if (modele.format !== 1 || modele.variables.join() !== NOMS.join()) throw new Error("ce modèle attend d'autres variables que ce programme");
  for (const a of modele.arbres) {
    const taille = a.variable.length;
    if (!taille || [a.seuil, a.gauche, a.droite, a.valeur].some((c) => c.length !== taille)) throw new Error("arbre incomplet");
    const apres = (n, suivant) => Number.isInteger(suivant) && suivant > n && suivant < taille;
    if (a.variable.some((v, n) => v >= NOMS.length || (v >= 0 && !(apres(n, a.gauche[n]) && apres(n, a.droite[n]))))) throw new Error("arbre impossible");
  }
  return modele;
}

let modele;
try {
  modele = charger(process.env.MODELE ?? "modele.json");
} catch (erreur) {
  console.error(`modèle refusé : ${erreur.message}`);
  process.exit(2);
}
const suivies = Object.entries(modele.reference).map(([nom, r]) => ({ nom, ...r, place: NOMS.indexOf(nom), compte: r.parts.map(() => 0) }));
const ecrire = (objet) => process.stdout.write(`${JSON.stringify(objet)}\n`);
let lues = 0, acceptees = 0, alertes = 0;
const refus = {};
for await (const ligne of createInterface({ input: process.stdin, crlfDelay: Infinity })) {
  if (!ligne.trim()) continue;
  lues++;
  try {
    const demande = lire(ligne);
    const x = variables(demande);
    const p = probabilite(modele, x);
    const alerte = p >= modele.seuil;
    acceptees++;
    alertes += Number(alerte);
    for (const s of suivies) s.compte[s.bornes.filter((b) => x[s.place] > b).length]++;
    ecrire({ disque: demande.disque, probabilite: p, alerte, regle: x[PROJECTION] >= SEUIL, version: modele.version });
  } catch (erreur) {
    if (!(erreur instanceof Refus)) throw erreur;
    refus[erreur.message] = (refus[erreur.message] ?? 0) + 1;
    ecrire({ refus: erreur.message, ligne: lues });
  }
}
const derive = acceptees ? Object.fromEntries(suivies.map((s) => [s.nom, psi(s.parts, s.compte)])) : {};
let etat = "stable";
if (!lues) etat = "vide";
else if (lues - acceptees > REFUS_ALERTE * lues) etat = "contrat";
else if (acceptees < ASSEZ) etat = "trop_peu";
else if (Math.max(0, ...Object.values(derive)) >= PSI_ALERTE) etat = "derive";
ecrire({ bilan: { lues, acceptees, alertes, refus, psi: derive, etat, version: modele.version } });
