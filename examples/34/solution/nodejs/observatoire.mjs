// Observatoire : choisir un acteur selon un besoin, surveiller l'état des projets.
import { readFile } from "node:fs/promises";

const EXCLUS = ["archivé", "arrêté", "introuvable"];
const PREFIXE = "https://github.com/";
const JOUR = 86_400_000;

class EntreeInvalide extends Error {}
const exiger = (condition, message) => { if (!condition) throw new EntreeInvalide(message); };
const lire = async (chemin) => JSON.parse(await readFile(chemin, "utf8"));

function raisonDEcart(fiche, besoin) {
  if (EXCLUS.includes(fiche.etat)) return `état : ${fiche.etat}`;
  if (besoin.licence_libre && fiche.type_licence !== "libre") return `licence : ${fiche.type_licence}`;
  // Object.hasOwn, et non « in » : un acteur nommé « constructor » trouverait sinon une propriété héritée.
  const notes = Object.hasOwn(besoin.notes, fiche.nom) ? besoin.notes[fiche.nom] : {};
  const absent = Object.keys(besoin.poids).sort().find((critere) => !Object.hasOwn(notes, critere));
  return absent === undefined ? null : `note absente : ${absent}`;
}

function choisir(fiches, besoin) {
  exiger(Array.isArray(fiches) && besoin?.poids && besoin.notes && typeof besoin.licence_libre === "boolean", "besoin incomplet");
  const poids = Object.entries(besoin.poids);
  const total = poids.reduce((somme, [, p]) => somme + p, 0);
  exiger(total > 0, "la somme des poids doit être positive");
  const retenus = [], ecartes = [];
  for (const fiche of fiches.filter((f) => f.couche === besoin.couche)) {
    const raison = raisonDEcart(fiche, besoin);
    if (raison) {
      ecartes.push({ nom: fiche.nom, raison });
      continue;
    }
    const somme = poids.reduce((s, [critere, p]) => s + p * besoin.notes[fiche.nom][critere], 0);
    // Il n'y a pas de division entière en JavaScript : Math.floor joue ce rôle.
    retenus.push({ nom: fiche.nom, note: Math.floor((200 * somme + total) / (2 * total)) });
  }
  retenus.sort((a, b) => b.note - a.note || (a.nom < b.nom ? -1 : 1));
  return [{ retenus, ecartes }, retenus.length ? 0 : 1];
}

/** Rend [code, corps]. Le code 0 signifie : aucune réponse exploitable. */
async function interroger(base, depot, jeton) {
  const headers = { "User-Agent": "observatoire", Accept: "application/vnd.github+json", ...(jeton && { Authorization: `Bearer ${jeton}` }) };
  try {
    const reponse = await fetch(`${base}/repos/${depot}`, { headers, signal: AbortSignal.timeout(10_000) });
    return [reponse.status, reponse.ok ? await reponse.json() : null];      // fetch ne lève pas d'erreur sur un 500.
  } catch {
    return [0, null];
  }
}

function jours(date) {
  const instant = Date.parse(date.slice(0, 10));      // Une date invalide donne NaN, et toute comparaison avec NaN est fausse.
  exiger(!Number.isNaN(instant), "date");
  return instant / JOUR;
}

async function veiller(fiches, base, jeton, aujourdHui, seuil) {
  exiger(Array.isArray(fiches) && Number.isInteger(seuil), "catalogue ou seuil");
  const bilan = { changements: [], deplaces: [], non_verifies: [], verifies: 0 };
  let quotaEpuise = false;
  for (const fiche of fiches) {                       // Un appel à la fois : le quota se surveille entre deux demandes.
    if (!fiche.depot?.startsWith(PREFIXE)) continue;
    const depot = fiche.depot.slice(PREFIXE.length);
    const [code, corps] = quotaEpuise ? [0, null] : await interroger(base, depot, jeton);
    quotaEpuise ||= code === 403 || code === 429;
    if (code !== 200 && code !== 404) {
      bilan.non_verifies.push(fiche.nom);
      continue;
    }
    bilan.verifies++;
    const apres = code === 404 ? "introuvable" : corps.archived ? "archivé" : aujourdHui - jours(corps.pushed_at) > seuil ? "peu actif" : "actif";
    if (apres !== fiche.etat) bilan.changements.push({ nom: fiche.nom, avant: fiche.etat, apres });
    if (corps && corps.full_name.toLowerCase() !== depot.toLowerCase()) bilan.deplaces.push({ nom: fiche.nom, vers: corps.full_name });
  }
  return [bilan, bilan.changements.length ? 1 : bilan.non_verifies.length ? 3 : 0];
}

async function principal([ordre, ...chemins]) {
  const env = process.env;
  if (ordre === "choisir" && chemins.length === 2) return choisir(...(await Promise.all(chemins.map(lire))));
  if (ordre === "veiller" && chemins.length === 1)
    return veiller(await lire(chemins[0]), env.GITHUB_API || "https://api.github.com", env.GITHUB_TOKEN || "",
      jours(env.AUJOURD_HUI || new Date().toISOString()), Number(env.SEUIL_JOURS || 180));
  throw new EntreeInvalide("usage : observatoire choisir CATALOGUE BESOIN | veiller CATALOGUE");
}

try {
  const [resultat, code] = await principal(process.argv.slice(2));
  console.log(JSON.stringify(resultat, null, 1));
  process.exitCode = code;
} catch (erreur) {
  console.error(`entrée invalide : ${erreur.message}`);
  process.exitCode = 2;
}
