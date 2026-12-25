// Prépare un jeu d'entraînement : une ligne annotée en entrée, une conversation ou un refus en sortie, puis un bilan.
import { readFileSync } from "node:fs";

const CODES = ["S1", "S2", "R1", "R2", "R3", "A1", "A2", "P1", "P2", "C1", "B1", "N0"];
const SECRETS = ["password=", "passwd=", "token=", "secret=", "api_key=", "authorization: bearer "];
const CONSIGNE = "Sort one server log line. Reply with one JSON object only.";
const TOURNURES_MIN = 3;

class Refus extends Error {}

const objet = (x) => typeof x === "object" && x !== null && !Array.isArray(x);
const simple = (x) => typeof x === "string" && x !== "" && !/[\x00-\x1f\x7f]/.test(x) && x.isWellFormed();
const minuscules = (x) => x.replace(/[A-Z]/g, (c) => c.toLowerCase());
const urgence = (code, ligne) => (code === "N0" ? "none" : ligne.startsWith("prod-") ? "high" : "low");
const apres = (ligne) => ligne.slice(ligne.indexOf(" ") + 1);

/** Ce qui reste quand on retire ce qui varie : la machine, la cible et les nombres. */
function tournure(ligne, cible) {
  const reste = cible ? apres(ligne).split(cible).join("{c}") : apres(ligne);
  return minuscules(reste).replace(/[0-9]+/g, "0");
}

function lire(texte) {
  let e;
  try {
    e = JSON.parse(texte);
  } catch {
    throw new Refus("json");
  }
  if (!objet(e)) throw new Refus("json");
  const { ligne, fiche } = e;
  if (!simple(ligne) || !ligne.includes(" ") || !objet(fiche) || Object.keys(fiche).sort().join() !== "code,target,urgency" || !Object.values(fiche).every(simple)) throw new Refus("champ");
  if (!CODES.includes(fiche.code)) throw new Refus("code");
  if (fiche.urgency !== urgence(fiche.code, ligne)) throw new Refus("urgence");
  if (!apres(ligne).includes(fiche.target)) throw new Refus("cible"); // Apprendre à recopier, jamais à inventer.
  if (SECRETS.some((s) => minuscules(ligne).includes(s))) throw new Refus("secret");
  return { ligne, fiche };
}

/** FNV-1a, 32 bits. Math.imul multiplie sur 32 bits ; « * » passerait par un nombre à virgule et perdrait la fin. */
function empreinte(texte) {
  let h = 0x811c9dc5;
  for (const o of Buffer.from(texte)) h = Math.imul(h ^ o, 0x01000193);
  return h >>> 0;
}

class Tri {
  #lignes = new Set();
  #tournures = new Map();
  constructor(interdites, maximum) {
    this.interdites = interdites;
    this.maximum = maximum;
  }

  garder(texte) {
    const { ligne, fiche } = lire(texte);
    const t = tournure(ligne, fiche.target);
    if (this.interdites.has(t)) throw new Refus("fuite");
    if (this.#lignes.has(ligne)) throw new Refus("doublon");
    const vue = this.#tournures.get(t) ?? { code: fiche.code, nombre: 0 };
    if (vue.code !== fiche.code) throw new Refus("contradiction");
    if (vue.nombre === this.maximum) throw new Refus("trop");
    this.#lignes.add(ligne);
    vue.nombre++;
    this.#tournures.set(t, vue);
    const s = JSON.stringify;
    const reponse = `{"code": ${s(fiche.code)}, "target": ${s(fiche.target)}, "urgency": ${s(fiche.urgency)}}`;
    return {
      code: fiche.code,
      part: empreinte(t) % 5 === 0 ? "validation" : "entrainement",
      tournure: t,
      messages: [{ role: "system", content: CONSIGNE }, { role: "user", content: ligne }, { role: "assistant", content: reponse }],
    };
  }
}

function duTest(chemin) {
  if (!chemin) return new Set();
  const lignes = readFileSync(chemin, "utf8").split("\n").filter(Boolean).map((l) => JSON.parse(l));
  return new Set(lignes.map((e) => tournure(e.ligne, e.fiche.target)));
}

function entier(nom, defaut) {
  const n = Number(process.env[nom] ?? defaut);
  if (!Number.isInteger(n)) throw new Error(`${nom} doit être un entier`);
  return n;
}

/** node:readline couperait aussi sur U+2028, un caractère permis dans du JSON. On ne coupe que sur le retour à la ligne. */
async function* lignes(flux) {
  let reste = "";
  flux.setEncoding("utf8");
  for await (const morceau of flux) {
    const parts = (reste + morceau).split("\n");
    reste = parts.pop();
    yield* parts;
  }
  if (reste) yield reste;
}

let tri, minimum;
try {
  tri = new Tri(duTest(process.env.TEST), entier("MAX", 20));
  minimum = entier("MIN", 10);
} catch (e) {
  console.error(`jeu de test ou réglage illisible : ${e.message}`);
  process.exit(2);
}

const refus = {}, parts = { entrainement: 0, validation: 0 };
const appris = Object.fromEntries(CODES.map((c) => [c, { exemples: 0, formes: new Set() }]));
let lues = 0, sortie = [];
for await (const texte of lignes(process.stdin)) {
  lues++;
  try {
    const { code, ...garde } = tri.garder(texte);
    parts[garde.part]++;
    if (garde.part === "entrainement") {
      appris[code].exemples++;
      appris[code].formes.add(garde.tournure);
    }
    sortie.push(JSON.stringify({ ligne: lues, ...garde }));
  } catch (e) {
    if (!(e instanceof Refus)) throw e;
    refus[e.message] = (refus[e.message] ?? 0) + 1;
    sortie.push(JSON.stringify({ ligne: lues, refus: e.message }));
  }
  if (sortie.length === 1000) {
    process.stdout.write(sortie.join("\n") + "\n");
    sortie = [];
  }
}
const gardees = parts.entrainement + parts.validation, c = Object.values(appris);
const etat = !gardees ? "vide" : c.some((x) => x.exemples < minimum) ? "insuffisant" : c.some((x) => x.formes.size < TOURNURES_MIN) ? "monotone" : "pret";
const codes = Object.fromEntries(CODES.map((k) => [k, { exemples: appris[k].exemples, tournures: appris[k].formes.size }]));
sortie.push(JSON.stringify({ bilan: { lues, gardees, refus, ...parts, codes, etat } }));
process.stdout.write(sortie.join("\n") + "\n");
