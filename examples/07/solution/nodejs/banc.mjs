// Banc d'essai de prompts : évaluer une version sur des cas, comparer deux versions, décider.
import { createHash } from "node:crypto";
import fs from "node:fs";
import path from "node:path";
import { setTimeout as attendre } from "node:timers/promises";

const FICHIERS = ["consigne.md", "exemples.jsonl", "etiquettes.txt"];
const DECISIONS = { accepter: 0, refuser: 3, indecis: 4 };
const nombre = (nom, defaut) => Number(process.env[nom] || defaut);

/** La demande est incorrecte : rien ne doit partir vers le modèle. */
class Usage extends Error {}

function lireJson(texte) {
  try {
    return JSON.parse(texte);
  } catch (erreur) {
    throw new Usage(erreur.message);
  }
}

function lire(chemin) {
  try {
    return fs.readFileSync(chemin, "utf8");
  } catch (erreur) {
    throw new Usage(erreur.message);
  }
}

const lireJsonl = (chemin) => lire(chemin).split("\n").filter((l) => l.trim()).map(lireJson);

/** Une version de prompt est un dossier. Son empreinte change dès qu'un octet change. */
function charger(dossier) {
  const hache = createHash("sha256");
  for (const nom of FICHIERS.filter((n) => fs.existsSync(path.join(dossier, n)))) {
    const octets = fs.readFileSync(path.join(dossier, nom));
    hache.update(`${nom}\n${octets.length}\n`).update(octets); // La taille en octets : « length » d'une chaîne compterait autre chose.
  }
  const etiquettes = lire(path.join(dossier, "etiquettes.txt")).split(/\s+/).filter(Boolean);
  const variables = new Map([["etiquettes", etiquettes.join(", ")]]);
  const consigne = lire(path.join(dossier, "consigne.md")).replace(/\{\{(\w+)\}\}/g, (_, nom) => {
    if (!variables.has(nom)) throw new Usage(`variable inconnue dans la consigne : ${nom}`);
    return variables.get(nom);
  }).trim();
  const exemples = path.join(dossier, "exemples.jsonl");
  return { empreinte: hache.digest("hex").slice(0, 12), etiquettes, consigne, exemples: fs.existsSync(exemples) ? lireJsonl(exemples) : [] };
}

/** Entoure les données de balises qu'elles ne peuvent pas refermer elles-mêmes. */
const encadrer = (donnees) => `<message>\n${donnees.replace(/<(\/?message>)/gi, "&lt;$1")}\n</message>`;

const messages = (prompt, entree) => [
  { role: "system", content: prompt.consigne },
  ...prompt.exemples.flatMap((e) => [{ role: "user", content: encadrer(e.entree) }, { role: "assistant", content: e.attendu }]),
  { role: "user", content: encadrer(entree) }];

/** Ramène la réponse à une étiquette connue, ou null. Aucune devinette : une phrase est hors format. */
function interpreter(prompt, texte) {
  const mot = texte.replace(/^[\s.*"'`«»]+|[\s.*"'`«»]+$/g, "").toLowerCase()
    .normalize("NFD").replace(/\p{Mn}/gu, ""); // NFD sépare la lettre de son accent, que l'on retire ensuite.
  return prompt.etiquettes.includes(mot) ? mot : null;
}

async function appeler(envoi) {
  const entetes = { "Content-Type": "application/json" };
  if (process.env.LLM_API_KEY) entetes.Authorization = `Bearer ${process.env.LLM_API_KEY}`;
  const corps = JSON.stringify({ model: process.env.LLM_MODEL || "faux-llm-1", messages: envoi, temperature: 0, max_completion_tokens: 16 });
  const essais = nombre("ESSAIS", 3);
  for (let essai = 1; ; essai++) {
    let raison, passager = true;
    try {
      const reponse = await fetch(`${process.env.LLM_BASE_URL}/chat/completions`,
        { method: "POST", headers: entetes, body: corps, signal: AbortSignal.timeout(60_000) });
      if (reponse.ok) {
        const recu = await reponse.json();
        return [recu.choices[0].message.content ?? "", recu.usage.total_tokens];
      }
      raison = `code ${reponse.status}`; // fetch ne lève rien pour un code 500 : il faut le lire.
      passager = reponse.status === 429 || reponse.status >= 500;
    } catch (erreur) {
      raison = erreur.message;
    }
    if (!passager || essai >= essais) throw new Error(raison);
    await attendre(nombre("ATTENTE_MS", 500) * 2 ** (essai - 1));
  }
}

async function evaluer(prompt, cas) {
  const lignes = Array(cas.length);
  let suivant = 0, jetons = 0;
  // Un seul fil : « suivant++ » ne peut pas être interrompu. Chaque ouvrier prend le cas suivant dès qu'il a fini le sien.
  const ouvrier = async () => {
    for (let i; (i = suivant++) < cas.length;) {
      const { id, entree, attendu } = cas[i], [texte, consommes] = await appeler(messages(prompt, entree));
      const obtenu = interpreter(prompt, texte);
      jetons += consommes;
      lignes[i] = { id, attendu, obtenu, juste: obtenu === attendu };
    }
  };
  await Promise.all(Array.from({ length: nombre("PARALLELE", 4) }, ouvrier)); // Un échec remonte : jamais de rapport partiel.
  return { version: prompt.empreinte, reussis: lignes.filter((x) => x.juste).length, total: lignes.length,
    hors_format: lignes.filter((x) => x.obtenu === null).length, jetons, cas: lignes };
}

/** Test des signes : si le changement ne valait rien, quelle chance d'un écart au moins aussi grand ? */
function probabilite(gagnes, perdus) {
  const n = gagnes + perdus;
  let terme = -n * Math.log(2), total = 0;
  for (let k = 0; k <= Math.min(gagnes, perdus); k++) {
    total += Math.exp(terme);
    if (k < n) terme += Math.log(n - k) - Math.log(k + 1);
  }
  return Math.min(1, 2 * total);
}

function comparer(reference, candidat, seuil) {
  const [avant, apres] = [reference, candidat].map((r) => new Map(r.cas.map((c) => [c.id, c])));
  if (!avant.size || avant.size !== apres.size || [...avant].some(([id, c]) => apres.get(id)?.attendu !== c.attendu)) {
    throw new Usage("les deux rapports ne portent pas sur les mêmes cas");
  }
  const ids = [...avant.keys()].sort();
  const gagnes = ids.filter((i) => apres.get(i).juste && !avant.get(i).juste);
  const perdus = ids.filter((i) => avant.get(i).juste && !apres.get(i).juste);
  const p = probabilite(gagnes.length, perdus.length);
  const decision = perdus.length > gagnes.length ? "refuser" // La charge de la preuve revient au changement.
    : gagnes.length > perdus.length && p <= seuil ? "accepter" : "indecis";
  return { gagnes, perdus, p: Math.round(p * 1e4) / 1e4, decision };
}

async function principal([action, un, deux, ...reste]) {
  if (deux && !reste.length && action === "evaluer" && process.env.LLM_BASE_URL) {
    console.log(JSON.stringify(await evaluer(charger(un), lireJsonl(deux))));
    return 0;
  }
  if (deux && !reste.length && action === "comparer") {
    const resultat = comparer(lireJson(lire(un)), lireJson(lire(deux)), nombre("SEUIL", 0.05));
    console.log(JSON.stringify(resultat));
    return DECISIONS[resultat.decision];
  }
  throw new Usage("usage : LLM_BASE_URL=… banc evaluer DOSSIER cas.jsonl | banc comparer reference.json candidat.json");
}

try {
  process.exitCode = await principal(process.argv.slice(2));
} catch (erreur) {
  const usage = erreur instanceof Usage;
  console.error(`erreur : ${usage ? "" : "évaluation incomplète, "}${erreur.message}`);
  process.exit(usage ? 2 : 1); // Arrêt immédiat : les autres appels en cours ne servent plus à rien.
}
