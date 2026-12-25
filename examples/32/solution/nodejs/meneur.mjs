// Le meneur d'une conversation vocale : à qui le tour, quelle phrase dire, quand se taire, et combien de temps a passé.
// Il ne contient ni oreille, ni modèle, ni voix. Il lit ce qui arrive, une ligne JSON par événement, et donne des ordres.
import { readFileSync } from "node:fs";

class Erreur extends Error {}

const r = JSON.parse(readFileSync(process.env.CONVERSATION, "utf8"));
if (r.coupure_ms < r.parole_min_ms) { // Sinon, un bruit couperait la réponse, puis serait ignoré : plus personne ne parlerait.
  console.error("coupure_ms doit valoir au moins parole_min_ms");
  process.exit(2);
}
const mots = (texte) => texte.split(/[ \t\r\n]+/).filter(Boolean);

let maintenant = 0, parole = false, voix = 0, silence = 0, debut = 0, fin = 0;
let tour = null, numero = 0, messages = [], interrompus = 0, ignores = 0;
const attendus = new Set();

// Une question, et sa réponse. Il n'y en a jamais deux à la fois.
const nouveauTour = (t) => ({
  numero, finParole: fin, tFin: t, tTexte: null, tDire: null, tLecture: null,
  reste: "", mots: [], // Ce que le modèle a écrit, et qui n'est pas encore une phrase.
  phrases: [], finies: 0, joue: null, complet: false,
});

// ---- À qui le tour ? ----
function son({ t, voix: probabilite }) {
  const seuil = tour?.joue && !parole ? r.seuil_coupure : r.seuil; // Il s'entend lui-même : on exige plus.
  const parle = probabilite >= seuil;
  if (parole) {
    if (parle) {
      silence = 0;
      fin = t + r.trame_ms;
      return [];
    }
    silence += r.trame_ms;
    return silence >= r.silence_ms ? finirParole(t) : [];
  }
  if (!parle) {
    voix = 0;
    return [];
  }
  if (voix === 0) debut = t;
  voix += r.trame_ms;
  if (voix < (tour ? r.coupure_ms : r.debut_ms)) return []; // Une toux ne coupe pas une réponse.
  parole = true;
  voix = silence = 0;
  fin = t + r.trame_ms;
  return [...interrompre(t), { ordre: "ecouter", t, debut }];
}

function finirParole(t) {
  parole = false;
  if (fin - debut < r.parole_min_ms) return ignorer(t, "trop court");
  numero++;
  tour = nouveauTour(t);
  attendus.add(numero);
  return [{ ordre: "transcrire", t, tour: numero, debut, fin }];
}

function ignorer(t, raison) {
  ignores++;
  return [{ ordre: "ignorer", t, raison }];
}

function interrompre(t) {
  if (!tour) return [];
  const coupe = tour, entendu = coupe.phrases.slice(0, coupe.finies);
  tour = null;
  interrompus++;
  if (coupe.joue) { // La phrase coupée : autant de mots que de temps écoulé.
    const m = coupe.phrases[coupe.joue.phrase - 1].split(" ");
    entendu.push(...m.slice(0, Math.floor((m.length * (t - coupe.joue.t)) / coupe.joue.duree)));
  }
  retenir("assistant", entendu.join(" "));
  return [{ ordre: "taire", t, tour: coupe.numero, entendu: entendu.join(" ") }];
}

// ---- La mémoire : ce qui a été dit et entendu, pas ce qui a été écrit ----
function retenir(role, texte) {
  if (!texte) return;
  if (messages.at(-1)?.role === role) messages.at(-1).texte += " " + texte;
  else messages.push({ role, texte });
  while (messages.length > r.memoire || (messages.length && messages[0].role !== "user")) messages.shift();
}

function recevoirTexte(o) {
  const { t } = o, texte = mots(o.texte).join(" ");
  if (!attendus.delete(o.tour)) return [];
  const actuel = tour?.numero === o.tour;
  const bas = texte.replace(/[A-Z]/g, (c) => c.toLowerCase());
  const raison = !texte ? "vide" : o.silence > r.silence_max ? "silence" : r.inventions.some((i) => bas.includes(i)) ? "invention" : null;
  if (raison) {
    if (actuel) tour = null;
    return ignorer(t, raison);
  }
  retenir("user", texte);
  if (!actuel) return []; // La personne a repris la parole : son début de phrase compte encore.
  tour.tTexte = t;
  return [{ ordre: "demander", t, tour: o.tour, messages }]; // Écrit tout de suite : aucune copie n'est nécessaire.
}

// ---- Du texte qui coule aux phrases à dire ----
function jeton(o) {
  const morceaux = (tour.reste + o.texte).split(/[ \t\r\n]/);
  tour.reste = morceaux.pop();
  return morceaux.flatMap((m) => recevoirMot(m, o.t));
}

function recevoirMot(brut, t) {
  const mot = brut.replace(/[*#`]/g, "");
  if (mot === "" || mot === "-") return [];
  tour.mots.push(mot);
  const n = tour.mots.length;
  const liste = n === 1 && /^[0-9]+.$/u.test(mot); // « 1. » ouvre une liste.
  if (/[.!?…]$/.test(mot) && !r.abreviations.includes(mot) && !liste && n >= r.mots_min) return dire(n, t);
  if (n < (tour.phrases.length ? r.phrase_max : r.premiere_max)) return [];
  const virgule = tour.mots.findLastIndex((m, i) => /[,;:]$/.test(m) && i + 1 >= r.mots_min);
  return dire(virgule >= 0 ? virgule + 1 : n, t);
}

function dire(n, t) {
  const texte = tour.mots.splice(0, n).join(" ");
  tour.phrases.push(texte);
  tour.tDire ??= t;
  return [{ ordre: "dire", t, tour: tour.numero, phrase: tour.phrases.length, texte }];
}

function secourir(t) {
  tour.reste = "";
  tour.mots = mots(r.secours);
  return dire(tour.mots.length, t);
}

function finReponse({ t }) {
  const ordres = recevoirMot(tour.reste, t);
  tour.reste = "";
  if (tour.mots.length) ordres.push(...dire(tour.mots.length, t));
  if (!tour.phrases.length) ordres.push(...secourir(t));
  tour.complet = true;
  return [...ordres, ...clore(t)];
}

function panne({ t }) {
  attendus.delete(tour.numero);
  tour.tTexte ??= t;
  tour.complet = true;
  return secourir(t);
}

// ---- La voix : ce qui est vraiment sorti du haut-parleur ----
function lecture({ t, phrase, etat, duree }) {
  if (etat === "debut") {
    if (tour.joue || phrase !== tour.finies + 1 || phrase > tour.phrases.length) throw new Erreur("lecture inattendue");
    tour.joue = { phrase, t, duree };
    if (tour.tLecture !== null) return [];
    tour.tLecture = t;
    return [{
      ordre: "latence", t, tour: tour.numero, attente: tour.tFin - tour.finParole, transcription: tour.tTexte - tour.tFin,
      modele: tour.tDire - tour.tTexte, voix: t - tour.tDire, total: t - tour.finParole,
    }];
  }
  if (tour.joue?.phrase !== phrase) throw new Erreur("lecture inattendue");
  tour.joue = null;
  tour.finies++;
  return clore(t);
}

function clore(t) {
  if (!tour.complet || tour.finies < tour.phrases.length) return [];
  const { numero: n, phrases } = tour;
  retenir("assistant", phrases.join(" "));
  tour = null;
  return [{ ordre: "fini", t, tour: n }];
}

// ---- Les événements ----
const entier = (minimum) => (v) => Number.isSafeInteger(v) && v >= minimum;
const part = (v) => typeof v === "number" && v >= 0 && v <= 1;
const JUSTE = {
  t: entier(0), tour: entier(1), phrase: entier(1), duree: entier(1), voix: part, silence: part,
  texte: (v) => typeof v === "string", etat: (v) => v === "debut" || v === "fin",
};
const GENRES = {
  son: [son, "voix"], texte: [recevoirTexte, "tour", "texte", "silence"], jeton: [jeton, "tour", "texte"], fin: [finReponse, "tour"],
  panne: [panne, "tour"], lecture: [lecture, "tour", "phrase", "etat"],
};

function traiter(ligne) {
  let o;
  try {
    o = JSON.parse(ligne);
  } catch {
    throw new Erreur("illisible");
  }
  const genre = o?.type;
  if (typeof genre !== "string" || !Object.hasOwn(GENRES, genre)) throw new Erreur("type inconnu");
  const [action, ...champs] = GENRES[genre];
  if (genre === "lecture" && o.etat === "debut") champs.push("duree");
  for (const c of ["t", ...champs]) if (!JUSTE[c](o[c])) throw new Erreur(`champ invalide : ${c}`);
  if (o.t < maintenant) throw new Erreur("temps en arrière");
  maintenant = o.t;
  if (genre === "son" || genre === "texte") return action(o);
  if (tour?.numero !== o.tour) return []; // Un tour déjà coupé : ses restes n'intéressent plus personne.
  if (tour.tTexte === null && genre !== "panne") throw new Erreur("réponse avant la question");
  if (tour.complet && genre !== "lecture") throw new Erreur("réponse déjà complète");
  return action(o);
}

// Un paquet peut couper une ligne, et même un caractère : on découpe sur l'octet « \n », pas sur le texte.
let attente = Buffer.alloc(0), n = 0;
function recevoir(ligne) {
  n++;
  const texte = ligne.toString("utf8");
  if (!texte.trim()) return "";
  let ordres;
  try {
    ordres = traiter(texte);
  } catch (e) {
    if (!(e instanceof Erreur)) throw e;
    ordres = [{ erreur: `ligne ${n} : ${e.message}` }];
  }
  return ordres.map((x) => JSON.stringify(x) + "\n").join("");
}
for await (const paquet of process.stdin) {
  const tout = Buffer.concat([attente, paquet]);
  let depart = 0, sortie = "";
  for (let i; (i = tout.indexOf(10, depart)) >= 0; depart = i + 1) sortie += recevoir(tout.subarray(depart, i));
  attente = tout.subarray(depart);
  if (sortie) process.stdout.write(sortie);
}
if (attente.length) process.stdout.write(recevoir(attente));
process.stdout.write(JSON.stringify({ ordre: "bilan", tours: numero, interrompus, ignores }) + "\n");
