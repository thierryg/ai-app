// Tokeniseur BPE, tête d'attention et échantillonneur, sans bibliothèque de calcul.
import { json } from "node:stream/consumers";

const exiger = (condition, raison) => { if (!condition) throw new TypeError(raison); };
const octets = (texte) => [...new TextEncoder().encode(texte)];    // Une chaîne JavaScript est en UTF-16 : il faut la convertir.

function fusionner(ids, [a, b], nouveau) {
  const sortie = [];
  for (let i = 0; i < ids.length; i++) {
    if (ids[i] === a && ids[i + 1] === b) {                        // Au-delà de la fin, ids[i + 1] vaut undefined : jamais égal.
      sortie.push(nouveau);
      i++;
    } else sortie.push(ids[i]);
  }
  return sortie;
}

// Deux tableaux identiques sont deux clés différentes pour une Map. Un seul nombre par paire, qui garde l'ordre des paires.
const BASE = 2 ** 26;

function entrainer(texte, nombre) {
  let ids = octets(texte);
  const fusions = [];
  while (fusions.length < nombre) {
    const vues = new Map();
    for (let i = 0; i + 1 < ids.length; i++) {
      const cle = ids[i] * BASE + ids[i + 1];
      vues.set(cle, (vues.get(cle) ?? 0) + 1);
    }
    let meilleure = 0, record = 1;
    for (const [cle, n] of vues) if (n > record || (n === record && n > 1 && cle < meilleure)) [meilleure, record] = [cle, n];
    if (record < 2) break;
    const paire = [Math.floor(meilleure / BASE), meilleure % BASE];
    ids = fusionner(ids, paire, 256 + fusions.length);
    fusions.push(paire);
  }
  return fusions;
}

// Dans l'ordre de l'apprentissage.
const encoder = (texte, fusions) => fusions.reduce((ids, paire, rang) => fusionner(ids, paire, 256 + rang), octets(texte));

function decoder(jetons, fusions) {
  const table = Array.from({ length: 256 }, (_, o) => [o]);
  const chercher = (jeton) => table[jeton] ?? exiger(false, "jeton inconnu");
  for (const [a, b] of fusions) table.push([...chercher(a), ...chercher(b)]);
  return jetons.flatMap(chercher);
}

function softmax(scores) {
  const haut = Math.max(...scores);                                // Sans cette soustraction, exp(1000) déborde.
  const exposants = scores.map((s) => Math.exp(s - haut));
  const somme = exposants.reduce((a, b) => a + b, 0);
  return exposants.map((e) => e / somme);
}

function attention(q, k, v, masque) {
  const largeur = (m, n) => m.every((ligne) => ligne.length === n);
  // Un indice hors du tableau rend undefined, puis NaN, sans un mot. Le contrôle vient donc avant le calcul.
  exiger(k.length && k.length === v.length && largeur(k, k[0].length) && largeur(q, k[0].length) && largeur(v, v[0].length), "dimensions incompatibles");
  const poids = q.map((requete, i) => softmax(k.map((cle, j) =>
    masque && j > i ? -Infinity : cle.reduce((s, x, c) => s + x * requete[c], 0) / Math.sqrt(cle.length))));
  const sortie = poids.map((rang) => v[0].map((_, c) => rang.reduce((s, p, j) => s + p * v[j][c], 0)));
  return { poids, sortie };
}

function distribution(scores, temperature, topK, topP) {
  let ordre = scores.map((_, i) => i).sort((a, b) => scores[b] - scores[a]);     // sort est stable depuis ES2019.
  if (temperature === 0) [ordre, temperature] = [ordre.slice(0, 1), 1];          // Choix glouton : diviser par zéro n'a pas de sens.
  if (topK) ordre = ordre.slice(0, topK);
  const p = softmax(ordre.map((i) => scores[i] / temperature));
  let garde = 0, total = 0;
  while (garde < p.length && total < topP) total += p[garde++];                  // Le plus petit groupe qui atteint top_p.
  const resultat = scores.map(() => 0);
  for (const [rang, i] of ordre.slice(0, garde).entries()) resultat[i] = p[rang] / total;
  return resultat;
}

function tirer(probabilites, hasard) {
  let total = 0;
  const i = probabilites.findIndex((p) => hasard < (total += p));
  return i >= 0 ? i : probabilites.findLastIndex((p) => p > 0);                  // Les arrondis peuvent laisser un total de 0,9999.
}

const COMMANDES = {
  entrainer: (d) => ({ fusions: entrainer(d.texte, d.nombre) }),
  encoder: (d) => ({ jetons: encoder(d.texte, d.fusions) }),
  decoder: (d) => ({ octets: decoder(d.jetons, d.fusions) }),
  attention: (d) => attention(d.q, d.k, d.v, d.masque),
  distribution: (d) => ({ probabilites: distribution(d.scores, d.temperature, d.top_k, d.top_p) }),
  tirer: (d) => ({ jeton: tirer(d.probabilites, d.hasard) }),
};

try {
  const demande = await json(process.stdin);
  exiger(Object.hasOwn(COMMANDES, demande.commande), "commande inconnue");
  console.log(JSON.stringify(COMMANDES[demande.commande](demande)));
} catch (erreur) {
  console.error(`entrée invalide : ${erreur.message}`);
  process.exitCode = 1;
}
