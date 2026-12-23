// Banc de mesure d'un serveur de modèles : temps du premier jeton et débit.
import { createInterface } from 'node:readline';
import { Readable } from 'node:stream';
import { text } from 'node:stream/consumers';

class Echec extends Error {}

async function mesurer(base, d) {
  let premier, dernier, jetons, fini = false;
  const debut = performance.now();                        // Horloge monotone, en millisecondes.
  try {
    const reponse = await fetch(`${base}/chat/completions`, {
      method: 'POST', headers: { 'Content-Type': 'application/json', Connection: 'close' },
      signal: AbortSignal.timeout((d.delai_s ?? 120) * 1000),
      body: JSON.stringify({ model: d.modele, max_tokens: d.max_jetons, temperature: 0, stream: true,
        stream_options: { include_usage: true }, messages: [{ role: 'user', content: d.prompt }] }),
    });
    if (reponse.status !== 200) {
      await reponse.body?.cancel();
      throw new Echec(`http_${reponse.status}`);
    }
    // Un paquet réseau peut contenir une demi-ligne, ou dix : readline recolle les morceaux.
    for await (const ligne of createInterface({ input: Readable.fromWeb(reponse.body) })) {
      if (!ligne.startsWith('data:')) continue;
      const donnee = ligne.slice(5).trim();
      if (donnee === '[DONE]') { fini = true; break; }
      const bloc = JSON.parse(donnee);
      if (bloc.usage) jetons = bloc.usage.completion_tokens;
      for (const { delta = {} } of bloc.choices ?? []) {
        if (delta.content || delta.reasoning_content || delta.reasoning) {
          dernier = performance.now();
          premier ??= dernier;
        }
      }
    }
  } catch (erreur) {
    if (erreur instanceof Echec) throw erreur;
    throw new Echec(erreur.name === 'TimeoutError' ? 'delai' : 'coupure');
  }
  if (!fini) throw new Echec('coupure');
  if (premier === undefined || !jetons) throw new Echec('vide');
  const ecriture = (dernier - premier) / 1000;
  return { ttft: premier - debut, jetons, debit: jetons > 1 && ecriture > 0 ? (jetons - 1) / ecriture : null };
}

function resumer(valeurs) {
  const v = valeurs.filter((x) => x !== null).sort((a, b) => a - b);   // Sans comparateur, 10 passerait avant 9.
  if (!v.length) return null;
  return { mediane: (v[(v.length - 1) >> 1] + v[v.length >> 1]) / 2, min: v[0], max: v.at(-1) };
}

const entier = (x, minimum) => Number.isSafeInteger(x) && x >= minimum;
let d;
const base = process.env.LLM_BASE_URL?.replace(/\/+$/, '');
try {
  d = JSON.parse(await text(process.stdin));
  if (!base || typeof d.modele !== 'string' || typeof d.prompt !== 'string' || !entier(d.chauffe, 0)
      || ![d.passages, d.simultanees, d.max_jetons].every((x) => entier(x, 1))) throw new Error('champ absent ou nombre invalide');
} catch (erreur) {
  console.error('demande invalide :', erreur.message);
  process.exit(2);
}
for (let i = 0; i < d.chauffe; i++) await mesurer(base, d).catch(() => {});

const mesures = [], echecs = {};
let restantes = d.passages;
const debut = performance.now();
await Promise.all(Array.from({ length: d.simultanees }, async () => {
  while (restantes-- > 0) {                               // Un seul fil : ce compteur partagé est sans danger.
    try {
      mesures.push(await mesurer(base, d));
    } catch (erreur) {
      echecs[erreur.message] = (echecs[erreur.message] ?? 0) + 1;
    }
  }
}));
const duree = (performance.now() - debut) / 1000;
console.log(JSON.stringify({ reussies: mesures.length, echecs, ttft_ms: resumer(mesures.map((m) => m.ttft)),
  debit: resumer(mesures.map((m) => m.debit)), debit_total: mesures.reduce((s, m) => s + m.jetons, 0) / duree }));
process.exit(mesures.length ? 0 : 1);
