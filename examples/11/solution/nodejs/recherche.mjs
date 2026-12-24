// Moteur de recherche hybride : exacte par le sens, BM25 par les mots, fusion RRF, et Qdrant pour passer à l'échelle.
import { createHash } from "node:crypto";
import fs from "node:fs";
import path from "node:path";
import readline from "node:readline";

const K1 = 1.2, B = 0.75, RRF = 60, PROFONDEUR = 20;

class Erreur extends Error {}

// Minuscules, sans accents, suites de lettres et de chiffres. La même fonction pour le corpus et la question.
const mots = (texte) => texte.toLowerCase().replaceAll("œ", "oe").replaceAll("æ", "ae")
  .normalize("NFD").replace(/\p{M}/gu, "").match(/[a-z0-9]+/g) ?? [];

function normaliser(vecteur) {
  const longueur = Math.sqrt(vecteur.reduce((s, x) => s + x * x, 0));
  if (!longueur || !Number.isFinite(longueur)) throw new Erreur("vecteur");
  return Float64Array.from(vecteur, (x) => x / longueur);
}

function produit(a, b) {
  let somme = 0;
  for (let i = 0; i < a.length; i++) somme += a[i] * b[i];
  return somme;
}

class Moteur {
  constructor(dossier) {
    this.fragments = fs.readFileSync(path.join(dossier, "corpus.jsonl"), "utf8").trim().split("\n").map((l) => JSON.parse(l));
    const octets = fs.readFileSync(path.join(dossier, "corpus.f32"));
    const n = this.fragments.length;
    this.dimension = octets.length / 4 / n;
    // « readFloatLE » précise l'ordre des octets ; un Float32Array prendrait celui de la machine.
    this.vecteurs = this.fragments.map((_, i) => normaliser(
      Array.from({ length: this.dimension }, (_, j) => octets.readFloatLE(4 * (i * this.dimension + j)))));

    const listes = this.fragments.map((f) => mots(`${f.titre}\n${f.texte}`));
    const moyenne = listes.reduce((s, l) => s + l.length, 0) / n;
    this.normes = listes.map((l) => K1 * (1 - B + (B * l.length) / moyenne));
    this.index = new Map(); // mot : Map(fragment, occurrences)
    listes.forEach((liste, i) => liste.forEach((mot) => {
      if (!this.index.has(mot)) this.index.set(mot, new Map());
      const presents = this.index.get(mot);
      presents.set(i, (presents.get(i) ?? 0) + 1);
    }));
  }

  // À score égal, l'identifiant décide : l'ordre ne dépend pas du hasard.
  classer(notes, k) {
    const id = (i) => this.fragments[i].id;
    return [...notes].sort((a, b) => b[1] - a[1] || (id(a[0]) < id(b[0]) ? -1 : 1)).slice(0, k);
  }

  permis(filtre) {
    return new Set(this.fragments.flatMap((f, i) => (Object.entries(filtre).every(([c, v]) => f[c] === v) ? [i] : [])));
  }

  valider(vecteur) {
    if (!Array.isArray(vecteur) || vecteur.length !== this.dimension || !vecteur.every((x) => typeof x === "number")) throw new Erreur("vecteur");
    return normaliser(vecteur);
  }

  exacte(vecteur, permis, k) {
    const requete = this.valider(vecteur);
    return this.classer([...permis].map((i) => [i, produit(requete, this.vecteurs[i])]), k);
  }

  bm25(question, permis, k) {
    const notes = new Map(), n = this.fragments.length;
    for (const mot of new Set(mots(question))) { // Un « Set » garde l'ordre d'arrivée.
      const presents = this.index.get(mot) ?? new Map();
      const rarete = Math.log(1 + (n - presents.size + 0.5) / (presents.size + 0.5));
      for (const [i, f] of presents) {
        if (permis.has(i)) notes.set(i, (notes.get(i) ?? 0) + (rarete * f * (K1 + 1)) / (f + this.normes[i]));
      }
    }
    return this.classer(notes, k);
  }

  hybride(question, vecteur, permis, k) {
    const notes = new Map();
    for (const liste of [this.exacte(vecteur, permis, PROFONDEUR), this.bm25(question, permis, PROFONDEUR)]) {
      liste.forEach(([i], rang) => notes.set(i, (notes.get(i) ?? 0) + 1 / (RRF + rang + 1)));
    }
    return this.classer(notes, k);
  }
}

// --- Qdrant, par son API HTTP ---

const collection = `/collections/${process.env.COLLECTION ?? "fragments"}`;

async function qdrant(methode, chemin, corps) {
  try {
    const reponse = await fetch((process.env.QDRANT_URL ?? "") + chemin, { method: methode, body: JSON.stringify(corps),
      headers: { "Content-Type": "application/json", "api-key": process.env.QDRANT_API_KEY ?? "" }, signal: AbortSignal.timeout(30_000) });
    if (methode === "PUT" && reponse.status === 409) return null; // La collection existe déjà.
    if (!reponse.ok) throw new Error(`HTTP ${reponse.status}`);
    return (await reponse.json()).result;
  } catch (cause) {
    throw new Erreur("qdrant", { cause });
  }
}

// Qdrant veut un UUID. On le tire de l'identifiant : réindexer remplace, sans jamais ajouter.
function numero(identifiant) {
  const h = createHash("sha256").update(identifiant).digest("hex");
  return [h.slice(0, 8), h.slice(8, 12), h.slice(12, 16), h.slice(16, 20), h.slice(20, 32)].join("-");
}

async function indexer(moteur) {
  await qdrant("PUT", collection, { vectors: { size: moteur.dimension, distance: "Cosine" } });
  // L'index du filtre avant les points : le graphe en tient alors compte.
  await qdrant("PUT", `${collection}/index?wait=true`, { field_name: "equipe", field_schema: "keyword" });
  const points = moteur.fragments.map((f, i) => ({ id: numero(f.id), vector: Array.from(moteur.vecteurs[i]), payload: f }));
  for (let i = 0; i < points.length; i += 64) await qdrant("PUT", `${collection}/points?wait=true`, { points: points.slice(i, i + 64) });
  return points.length;
}

async function chercherQdrant(moteur, requete, k) {
  const corps = { query: Array.from(moteur.valider(requete.vecteur)), limit: k, with_payload: ["id"] };
  const filtres = Object.entries(requete.filtre ?? {});
  if (filtres.length) corps.filter = { must: filtres.map(([key, value]) => ({ key, match: { value } })) };
  if (requete.ef !== undefined) corps.params = { hnsw_ef: requete.ef };
  const { points } = (await qdrant("POST", `${collection}/points/query`, corps)) ?? {};
  if (!Array.isArray(points)) throw new Erreur("qdrant");
  return points.map((p) => ({ id: p.payload.id, score: p.score }));
}

// --- Une requête par ligne ---

async function repondre(moteur, ligne) {
  let requete;
  try { requete = JSON.parse(ligne); } catch { throw new Erreur("json"); }
  if (requete === null || typeof requete !== "object" || Array.isArray(requete)) throw new Erreur("json");
  const { mode, k = 5, question, vecteur, filtre = {} } = requete;
  if (!["exacte", "bm25", "hybride", "qdrant"].includes(mode)) throw new Erreur("mode");
  if (!Number.isInteger(k) || k < 1 || k > 100) throw new Erreur("k");
  if (["bm25", "hybride"].includes(mode) && typeof question !== "string") throw new Erreur("question");
  if (mode === "qdrant") return chercherQdrant(moteur, requete, k);
  const permis = moteur.permis(filtre);
  const trouves = mode === "exacte" ? moteur.exacte(vecteur, permis, k)
    : mode === "bm25" ? moteur.bm25(question, permis, k) : moteur.hybride(question, vecteur, permis, k);
  return trouves.map(([i, score]) => ({ id: moteur.fragments[i].id, score }));
}

const [dossier, commande, ...reste] = process.argv.slice(2);
if (!dossier || reste.length || ![undefined, "indexer"].includes(commande)) {
  console.error("Usage : recherche DOSSIER [indexer]");
  process.exit(1);
}
const moteur = new Moteur(dossier);
if (commande) {
  console.log(JSON.stringify({ indexes: await indexer(moteur) }));
} else {
  for await (const ligne of readline.createInterface({ input: process.stdin })) {
    try {
      console.log(JSON.stringify({ resultats: await repondre(moteur, ligne) }));
    } catch (erreur) {
      if (!(erreur instanceof Erreur)) throw erreur;
      console.log(JSON.stringify({ erreur: erreur.message }));
    }
  }
}
