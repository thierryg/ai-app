// Un relecteur : il lit une modification, interroge un modèle fichier par fichier, et ne garde que les remarques vérifiables.
import { readFileSync } from 'node:fs';

const GRAVITES = ['bloquant', 'important', 'mineur'];
const SECRETS = ['secret', 'token', 'password', 'motdepasse', 'mot_de_passe', 'api_key', 'cle_api'];

class Illisible extends Error {}

// ---- Lire la modification ----
// Rend [{nom, lignes}]. Une ligne : [signe, numéro dans la nouvelle version, texte]. Les compteurs de « @@ » décident, pas l'apparence.
function lire(texte) {
  const fichiers = [];
  let lignes = null, ancien = 0, nouveau = 0, numero = 0;
  for (const [i, l] of texte.split('\n').entries()) {
    if (ancien > 0 || nouveau > 0) {
      const signe = l.slice(0, 1);
      if (signe === '\\') continue; // « \ No newline at end of file »
      if (!['+', '-', ' '].includes(signe) || (signe === '+' && !nouveau) || (signe === '-' && !ancien)) throw new Illisible(`ligne ${i + 1} : modification coupée`);
      if (signe !== '+') ancien--;
      if (signe !== '-') nouveau--;
      lignes?.push([signe, signe === '-' ? 0 : numero, l.slice(1)]);
      if (signe !== '-') numero++;
    } else if (l.startsWith('+++ ')) {
      const nom = l.slice(4).split('\t')[0];
      lignes = nom === '/dev/null' ? null : []; // Un fichier supprimé n'a plus rien à relire.
      if (lignes) fichiers.push({ nom: nom.startsWith('b/') ? nom.slice(2) : nom, lignes });
    } else {
      const m = /^@@ -\d+(?:,(\d+))? \+(\d+)(?:,(\d+))? @@/.exec(l);
      if (!m) continue;
      if (!lignes && !fichiers.length && !texte.includes('+++ ')) throw new Illisible(`ligne ${i + 1} : aucun nom de fichier`);
      [ancien, numero, nouveau] = [Number(m[1] ?? 1), Number(m[2]), Number(m[3] ?? 1)];
    }
  }
  if (ancien > 0 || nouveau > 0) throw new Illisible('modification coupée');
  return fichiers;
}

// Rend [texte, vrai si un secret a été caché]. Ce qui part chez un fournisseur ne revient pas.
function masquer(texte) {
  const bas = texte.replace(/[A-Z]/g, (c) => c.toLowerCase());
  const places = SECRETS.map((s) => [bas.indexOf(s), s.length]).filter(([i]) => i >= 0).map(([i, n]) => i + n);
  if (!places.length) return [texte, false];
  let debut = Math.min(...places);
  while (debut < texte.length && !'=:'.includes(texte[debut])) debut++;
  debut++;
  while (texte[debut] === ' ') debut++;
  if (texte[debut] !== '"' && texte[debut] !== "'") return [texte, false];
  const fin = texte.indexOf(texte[debut], debut + 1);
  if (fin < 0 || [...texte.slice(debut + 1, fin)].length < 8) return [texte, false];
  return [`${texte.slice(0, debut + 1)}***${texte.slice(fin)}`, true];
}

const ignore = (nom, motifs) => motifs.some((m) => (m.startsWith('*') ? nom.endsWith(m.slice(1)) : m.endsWith('*') ? nom.startsWith(m.slice(0, -1)) : nom === m));

// ---- Interroger ----
let appels = 0;

// Rend {remarques} ou {raison}. Un second essai si le serveur est occupé, jamais trois.
async function demander(regles, nom, lignes) {
  const montrees = lignes.map(([s, n, t]) => `${s} ${String(n || '').padStart(4)}| ${t}`).join('\n');
  const body = JSON.stringify({
    model: process.env.LLM_MODEL ?? 'faux-llm-1', temperature: 0, max_tokens: regles.jetons,
    response_format: { type: 'json_schema', json_schema: { name: 'revue', strict: true, schema: regles.schema } },
    messages: [{ role: 'system', content: regles.consigne }, { role: 'user', content: `Fichier : ${nom}\n${montrees}` }],
  });
  const headers = { 'Content-Type': 'application/json' };
  if (process.env.LLM_API_KEY) headers.Authorization = `Bearer ${process.env.LLM_API_KEY}`;
  let raison;
  for (let essai = 1; essai <= 2; essai++) {
    appels++;
    let reponse, corps;
    try {
      reponse = await fetch(`${process.env.LLM_BASE_URL}/chat/completions`, { method: 'POST', headers, body, signal: AbortSignal.timeout(120_000) });
      corps = await reponse.text();
    } catch {
      raison = 'serveur injoignable';
      continue;
    }
    if (reponse.status !== 200) {
      raison = `HTTP ${reponse.status}`;
      if (reponse.status !== 429 && reponse.status < 500) return { raison };
      continue;
    }
    try {
      const choix = JSON.parse(corps).choices[0];
      if (choix.finish_reason !== 'stop') return { raison: 'réponse coupée' };
      const { remarques } = JSON.parse(choix.message.content);
      return Array.isArray(remarques) ? { remarques } : { raison: 'réponse illisible' };
    } catch {
      return { raison: 'réponse illisible' };
    }
  }
  return { raison };
}

// ---- Vérifier : une remarque se mérite ----
// Rend [numéro de ligne corrigé, null], ou [numéro annoncé, raison de l'écarter].
function verifier(regles, r, visibles) {
  let ligne = Number.isInteger(r?.ligne) ? r.ligne : 0;
  if (!ligne || !['citation', 'probleme', 'scenario', 'gravite'].every((c) => typeof r[c] === 'string') || !GRAVITES.includes(r.gravite)) return [ligne, 'mal formée'];
  if (!r.scenario.trim()) return [ligne, 'sans scénario']; // « Ce serait mieux autrement » n'est pas un défaut.
  const citation = r.citation.trim();
  const places = visibles.filter(([, t]) => citation && t.includes(citation)).map(([n]) => n);
  if (!places.includes(ligne)) { // Les modèles comptent mal, mais recopient bien : la citation corrige le numéro.
    if (places.length !== 1) return [ligne, places.length ? 'citation ambiguë' : 'citation introuvable'];
    [ligne] = places;
  }
  return [ligne, GRAVITES.indexOf(r.gravite) > GRAVITES.indexOf(regles.gravite_min) ? 'sous le seuil' : null];
}

async function relire(regles, texte) {
  const gardees = [], ecartees = [], non_relus = [];
  for (const { nom, lignes } of lire(texte)) {
    if (ignore(nom, regles.ignorer)) continue;
    const propres = lignes.map(([signe, numero, brut]) => {
      const [t, secret] = masquer(brut);
      // Une règle suffit : on ne demande pas à un modèle ce qu'un programme sait.
      if (secret && signe === '+') gardees.push({ fichier: nom, ligne: numero, gravite: 'bloquant', probleme: 'secret écrit dans le code', scenario: "quiconque lit le dépôt peut s'en servir", source: 'regle' });
      return [signe, numero, t];
    });
    if (propres.every(([s]) => s === ' ')) continue;
    const { remarques, raison } = await demander(regles, nom, propres);
    if (raison) {
      non_relus.push({ fichier: nom, raison });
      continue;
    }
    const visibles = propres.filter(([s]) => s !== '-').map(([, n, t]) => [n, t]);
    for (const r of remarques) {
      const [ligne, ecart] = verifier(regles, r, visibles);
      if (ecart) ecartees.push({ fichier: nom, ligne, raison: ecart });
      else gardees.push({ fichier: nom, ligne, gravite: r.gravite, probleme: r.probleme, scenario: r.scenario, source: 'modele' });
    }
  }
  const remarques = [], vues = new Set();
  gardees.sort((a, b) => GRAVITES.indexOf(a.gravite) - GRAVITES.indexOf(b.gravite) || Buffer.compare(Buffer.from(a.fichier), Buffer.from(b.fichier)) || a.ligne - b.ligne);
  for (const r of gardees) {
    const place = `${r.ligne} ${r.fichier}`;
    const raison = vues.has(place) ? 'doublon' : remarques.length >= regles.maximum && r.gravite !== 'bloquant' ? 'au-delà du maximum' : null;
    vues.add(place);
    if (raison) ecartees.push({ fichier: r.fichier, ligne: r.ligne, raison });
    else remarques.push(r);
  }
  const verdict = remarques.some((r) => r.gravite === 'bloquant') ? 'bloquer' : non_relus.length ? 'incomplet' : remarques.length ? 'commenter' : 'rien';
  return { verdict, remarques, ecartees, non_relus, appels };
}

try {
  const r = await relire(JSON.parse(readFileSync(process.env.REGLES, 'utf8')), readFileSync(0, 'utf8'));
  console.log(JSON.stringify(r));
  process.exitCode = ['bloquer', 'incomplet'].includes(r.verdict) ? 1 : 0;
} catch (e) {
  if (!(e instanceof Illisible)) throw e;
  console.error(e.message);
  process.exitCode = 2;
}
