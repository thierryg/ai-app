// Le relais d'un assistant documentaire : des versions scellées, un canari, des gardes, un journal que l'on peut rejouer.
// Une ligne JSON entre, une ligne JSON sort : question, retour, rejouer, canari, promouvoir, revenir, etat.
import { createHash } from "node:crypto";
import { appendFileSync, existsSync, readFileSync, readdirSync, renameSync, writeFileSync } from "node:fs";
import { basename, join } from "node:path";

const PIECES = ["prompt", "modele", "parametres", "index", "gardes", "jeu"];
const { VERSIONS, ETAT, JOURNAL, LLM_BASE_URL, MINIMUM = "20", MARGE = "0.1" } = process.env;

class Refus extends Error {}

const empreinte = (texte) => createHash("sha256").update(texte).digest("hex");
// Une version est la somme de ses pièces : changer un octet de l'une change le nom de l'ensemble.
const identifiant = (pieces) => empreinte(PIECES.map((p) => `${p}\n${empreinte(pieces[p])}\n`).join("")).slice(0, 12);
const minuscules = (texte) => texte.replace(/[A-Z]/g, (c) => c.toLowerCase());   // A à Z seulement, comme partout.
// Lettres et chiffres ASCII, ou caractères non ASCII, sur au moins quatre OCTETS.
const mots = (texte) => new Set((minuscules(texte).match(/[a-z0-9\u0080-\uffff]+/g) ?? []).filter((m) => Buffer.byteLength(m) >= 4));

function fnv(texte) {
  let h = 2166136261;
  for (const o of Buffer.from(texte)) h = Math.imul(h ^ o, 16777619);
  return h >>> 0;
}

function lignesDe(texte) {
  return texte.split("\n").filter((l) => l.trim()).map((l) => JSON.parse(l));
}

function ouvrir(fichier) {
  const { id, pieces } = JSON.parse(readFileSync(join(VERSIONS, fichier), "utf8"));
  if (id !== basename(fichier, ".json") || identifiant(pieces) !== id) throw new Error(`${fichier} : la version a été modifiée après avoir été scellée`);
  return {
    id, prompt: pieces.prompt, modele: pieces.modele, parametres: JSON.parse(pieces.parametres), gardes: JSON.parse(pieces.gardes),
    index: lignesDe(pieces.index).map((i) => ({ ...i, mots: mots(i.texte) })),
  };
}

const versions = new Map(), traces = new Map(), compteurs = {};
let etat, essai = {};

function enregistrer(changements) {
  Object.assign(etat, changements);
  essai = {};                                                      // Une nouvelle comparaison commence.
  writeFileSync(`${ETAT}.tmp`, JSON.stringify(etat) + "\n");
  renameSync(`${ETAT}.tmp`, ETAT);
  return { ...etat };
}

// La même personne reste du même côté. Augmenter la part ne fait qu'ajouter des personnes.
const choisir = (utilisateur) => (etat.canari && fnv(utilisateur) % 100 < etat.part ? etat.canari : etat.stable);

function compter(version, cle, n = 1) {
  compteurs[version] ??= { demandes: 0, gardes: 0, mauvais: 0, pannes: 0, modele_inattendu: 0, jetons: 0 };
  compteurs[version][cle] += n;
}

function mesurer(version, demande, echec) {
  const e = (essai[version] ??= { n: 0, rates: 0 });
  e.n += demande;
  e.rates += echec;
}

/** Le canari échoue-t-il nettement plus que la version stable, pendant la même période ? */
function signaler(r) {
  const { canari, stable } = etat;
  if (!canari) return r;
  const c = essai[canari] ?? { n: 0, rates: 0 }, s = essai[stable] ?? { n: 0, rates: 0 };
  if (c.n < Number(MINIMUM) || s.n === 0 || c.rates / c.n <= s.rates / s.n + Number(MARGE)) return r;
  enregistrer({ canari: null, part: 0 });
  return { ...r, evenement: `retour arrière : ${canari} échoue ${c.rates} fois sur ${c.n}, ${stable} ${s.rates} fois sur ${s.n}` };
}

/** Tout ce qui part vers le modèle, reconstruit à l'identique depuis la version et la question. */
function preparer(v, question) {
  const q = mots(question);
  const passages = v.index.map((p, i) => ({ p, i, note: [...q].filter((m) => p.mots.has(m)).length })).filter((x) => x.note)
    .sort((a, b) => b.note - a.note || a.i - b.i).slice(0, v.parametres.passages).map((x) => x.p);
  return [passages.map((p) => p.id), "Passages :\n" + passages.map((p) => `[${p.id}] ${p.texte}\n`).join("") + `\nQuestion : ${question}`];
}

async function appeler(v, utilisateur) {
  try {
    const r = await fetch(`${LLM_BASE_URL.replace(/\/$/, "")}/chat/completions`, {
      method: "POST", headers: { "Content-Type": "application/json" }, signal: AbortSignal.timeout(60_000),
      body: JSON.stringify({
        model: v.modele, temperature: v.parametres.temperature, max_tokens: v.parametres.max_tokens,
        messages: [{ role: "system", content: v.prompt }, { role: "user", content: utilisateur }],
      }),
    });
    if (!r.ok) return null;
    const d = await r.json();
    return { texte: d.choices[0].message.content, modele: d.model, jetons: d.usage.prompt_tokens + d.usage.completion_tokens };
  } catch {
    return null;
  }
}

async function repondre(question, utilisateur) {
  const v = versions.get(choisir(utilisateur)), g = v.gardes, lettres = [...question];
  const e = {
    trace: `t${traces.size + 1}`, version: v.id, personne: fnv(utilisateur).toString(16).padStart(8, "0"), question,
    passages: [], demande: null, brut: null, modele: null, jetons: 0, garde: null,
  };
  if (lettres.length > g.longueur_max) {
    e.garde = "entree : trop longue";
    e.question = lettres.slice(0, g.longueur_max).join("");
  } else if (g.entree.some((x) => minuscules(question).includes(x))) e.garde = "entree : interdite";
  else {
    const [passages, message] = preparer(v, question);
    e.passages = passages;
    if (!passages.length) e.garde = "entree : aucun passage";
    else {
      e.demande = empreinte(`${v.prompt}\n${message}`);
      const r = await appeler(v, message);
      if (r) Object.assign(e, { brut: r.texte, modele: r.modele, jetons: r.jetons });
      else e.garde = "panne";
    }
  }
  const sources = e.passages.filter((i) => e.brut?.includes(`[${i}]`));
  if (e.brut !== null) {
    if (g.sortie.some((x) => minuscules(e.brut).includes(x))) e.garde = "sortie : interdite";
    else if (g.source && !sources.length) e.garde = "sortie : sans source";
  }
  traces.set(e.trace, e);
  appendFileSync(JOURNAL, JSON.stringify(e) + "\n");

  compter(v.id, "demandes");
  compter(v.id, "jetons", e.jetons);
  if (e.garde) compter(v.id, e.garde === "panne" ? "pannes" : "gardes");
  const inattendu = e.modele !== null && e.modele !== v.modele;
  if (inattendu) compter(v.id, "modele_inattendu");
  mesurer(v.id, 1, e.garde === "panne" || e.garde?.startsWith("sortie") ? 1 : 0);
  const r = { trace: e.trace, version: v.id, reponse: e.garde ? g.repli : e.brut, sources: e.garde ? [] : sources, garde: e.garde };
  if (inattendu) r.alerte = `modèle inattendu : ${e.modele} au lieu de ${v.modele}`;
  return signaler(r);
}

function trace(t) {
  if (!traces.has(t)) throw new Refus("trace inconnue");
  return traces.get(t);
}

function noter(t, avis) {
  const e = trace(t);
  if (avis !== "bon" && avis !== "mauvais") throw new Refus("avis : bon ou mauvais");
  if (e.avis) throw new Refus("trace déjà notée");
  e.avis = avis;                                                   // En mémoire seulement : le journal ne se réécrit pas.
  if (avis === "mauvais") {
    compter(e.version, "mauvais");
    if (!e.garde) mesurer(e.version, 0, 1);                        // Une réponse déjà comptée en échec ne l'est pas deux fois.
  }
  return signaler({ note: t, avis });
}

async function rejouer(t) {
  const e = trace(t);
  if (e.demande === null) throw new Refus("aucun appel au modèle à rejouer");
  const v = versions.get(e.version);
  if (!v) throw new Refus(`version ${e.version} introuvable`);
  const [passages, message] = preparer(v, e.question);
  const meme_demande = JSON.stringify(passages) === JSON.stringify(e.passages) && empreinte(`${v.prompt}\n${message}`) === e.demande;
  const r = await appeler(v, message);
  if (!r) throw new Refus("panne");
  return { rejeu: t, version: v.id, meme_demande, meme_modele: r.modele === e.modele, meme_reponse: r.texte === e.brut, avant: e.brut, apres: r.texte };
}

async function ordre(o) {
  if (typeof o?.question === "string" && typeof o.utilisateur === "string" && o.question.trim()) return repondre(o.question, o.utilisateur);
  if (typeof o?.retour === "string") return noter(o.retour, o.avis);
  if (typeof o?.rejouer === "string") return rejouer(o.rejouer);
  if (typeof o?.canari === "string") {
    if (!versions.has(o.canari)) throw new Refus("version inconnue");
    if (o.canari === etat.stable) throw new Refus("cette version est déjà en service");
    if (!Number.isInteger(o.part) || o.part < 1 || o.part > 99) throw new Refus("part : de 1 à 99");
    return enregistrer({ canari: o.canari, part: o.part });
  }
  if (o?.promouvoir === true) {
    if (!etat.canari) throw new Refus("aucun canari");
    return enregistrer({ stable: etat.canari, precedente: etat.stable, canari: null, part: 0 });
  }
  if (o?.revenir === true) {
    if (etat.canari) return enregistrer({ canari: null, part: 0 });
    if (!etat.precedente) throw new Refus("aucune version précédente");
    return enregistrer({ stable: etat.precedente, precedente: etat.stable });
  }
  if (o?.etat === true) return { stable: etat.stable, canari: etat.canari ?? null, part: etat.part, versions: compteurs };
  throw new Refus("ordre inconnu");
}

/** Des lignes coupées sur « \n » et rien d'autre : readline coupe aussi, selon la version, sur U+2028. */
async function* entree() {
  let reste = Buffer.alloc(0);
  for await (const bloc of process.stdin) {
    reste = Buffer.concat([reste, bloc]);
    for (let i; (i = reste.indexOf(10)) >= 0; reste = reste.subarray(i + 1)) yield reste.toString("utf8", 0, i);
  }
  if (reste.length) yield reste.toString();
}

try {
  for (const f of readdirSync(VERSIONS).filter((f) => f.endsWith(".json"))) versions.set(basename(f, ".json"), ouvrir(f));
  etat = JSON.parse(readFileSync(ETAT, "utf8"));
  for (const v of [etat.stable, etat.canari]) if (v && !versions.has(v)) throw new Error(`version ${v} introuvable`);
  if (existsSync(JOURNAL)) for (const e of lignesDe(readFileSync(JOURNAL, "utf8"))) traces.set(e.trace, e);
} catch (e) {
  console.error(`démarrage refusé : ${e.message}`);
  process.exit(2);
}
for await (const ligne of entree()) {
  let r;
  try {
    r = await ordre(JSON.parse(ligne));
  } catch (e) {
    if (!(e instanceof Refus || e instanceof SyntaxError)) throw e;
    r = { erreur: e instanceof Refus ? e.message : "json" };
  }
  process.stdout.write(JSON.stringify(r) + "\n");
}
