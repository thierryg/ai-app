// Un veilleur : il apprend l'habitude, voit ce qui s'en écarte, regroupe les alertes, et classe les causes avec leurs preuves.
// Il ne répare rien. Il propose un geste à une personne, ou explique pourquoi il n'en propose pas.
import { readFileSync } from "node:fs";

const SEMAINE = 7 * 86400, HEURE = 3600;
class Erreur extends Error {}

const topologie = JSON.parse(readFileSync(process.env.TOPOLOGIE, "utf8"));
const services = new Map(Object.entries(topologie.services)), r = topologie.reglages, maintenances = topologie.maintenances ?? [], runbooks = topologie.runbooks ?? [];

/** Tout ce dont un service dépend, de près ou de loin. */
function descendre(service) {
  const vus = new Set(), pile = [...services.get(service)];
  while (pile.length) {
    const s = pile.pop();
    if (!vus.has(s)) {
      vus.add(s);
      pile.push(...services.get(s));
    }
  }
  return vus;
}
const sous = new Map([...services.keys()].map((s) => [s, descendre(s)]));
const series = new Map(), changements = [];
let incidents = [], silence = 0, maintenant = 0;

function mediane(valeurs) {
  const v = [...valeurs].sort((a, b) => a - b), m = Math.floor(v.length / 2);
  return v.length % 2 ? v[m] : (v[m - 1] + v[m]) / 2;
}
const arrondi = (x) => Math.floor(x * 10 + 0.5) / 10; // Le même dans tous les langages.

// ---- Détecter : comparer à la même heure de la même journée, les semaines d'avant ----
/** La médiane, et l'écart habituel autour d'elle. Une journée folle ne les déplace presque pas. */
function reperer(passe) {
  if (passe.length < r.minimum) return null;
  const centre = mediane(passe);
  return { centre, echelle: Math.max(1.4826 * mediane(passe.map((x) => Math.abs(x - centre))), r.plancher * Math.abs(centre), 0.001) };
}

function mesurer({ mesure, service, t, v }) {
  const cle = JSON.stringify([service, mesure]), semaine = Math.floor(t / SEMAINE), heure = Math.floor(t / HEURE), numero = heure % 168;
  if (!series.has(cle)) series.set(cle, { cases: new Map(), suite: 0, quand: -1, repere: null });
  const s = series.get(cle);
  if (!s.cases.has(numero)) s.cases.set(numero, []);
  const points = s.cases.get(numero);
  if (s.quand !== heure) {
    s.quand = heure;
    s.repere = reperer(points.filter((p) => p.semaine >= semaine - r.memoire && p.semaine < semaine).map((p) => p.v));
  }
  points.push({ semaine, v });
  if (!s.repere) return []; // Pas assez de passé : on se tait, plutôt que d'inventer.
  const ecart = (v - s.repere.centre) / s.repere.echelle;
  s.suite = Math.abs(ecart) >= r.seuil ? s.suite + 1 : 0;
  if (s.suite < r.suite) return [];
  alerter(service, mesure, t);
  return s.suite > r.suite ? [] : [{ alerte: mesure, service, t, v, attendu: arrondi(s.repere.centre), ecart: arrondi(ecart) }];
}

// ---- Regrouper ----
const modulo = (a, b) => ((a % b) + b) % b; // En JavaScript, -1 % 7 vaut -1.
const enMaintenance = (service, t) => maintenances.some((m) => m.services.includes(service) && modulo(t - m.debut, SEMAINE) < m.duree);
/** L'un dépend de l'autre, ou les deux s'appuient directement sur le même service. */
const lies = (a, b) => a === b || sous.get(a).has(b) || sous.get(b).has(a) || services.get(a).some((s) => services.get(b).includes(s));

function alerter(service, nom, t) {
  if (enMaintenance(service, t)) return void silence++;
  const proches = incidents.filter((i) => t - i.fin <= r.fenetre && [...i.services.keys()].some((s) => lies(service, s)));
  let i = proches.shift();
  for (const autre of proches) fusionner(i, autre); // Cette alerte fait le pont : c'était le même incident.
  if (!i) incidents.push((i = { debut: t, alertes: 0, services: new Map() }));
  i.fin = t;
  i.alertes++;
  noter(i, service, nom, t);
}

function noter(i, service, nom, t) {
  if (!i.services.has(service)) i.services.set(service, new Map());
  const noms = i.services.get(service);
  noms.set(nom, Math.min(t, noms.get(nom) ?? t));
}

function fusionner(i, autre) {
  i.alertes += autre.alertes;
  for (const [service, noms] of autre.services) for (const [nom, t] of noms) noter(i, service, nom, t);
  incidents = incidents.filter((x) => x !== autre);
}

// ---- Chercher la cause : des points, et surtout des raisons ----
const alphabet = (a, b) => (a < b ? -1 : a > b ? 1 : 0);

function causes(i) {
  const touches = [...i.services.keys()], candidats = new Set(touches.flatMap((s) => [s, ...sous.get(s)]));
  return [...candidats].map((c) => {
    const explique = touches.filter((s) => s === c || sous.get(s).has(c)).length, noms = i.services.get(c);
    const pour = [`explique ${explique} services sur ${touches.length}`], contre = [];
    let points = Math.floor((explique * 100) / touches.length);
    if (noms) {
      const retard = Math.min(...noms.values()) - i.debut;
      pour.push("en alerte : " + [...noms.keys()].sort(alphabet).join(", "));
      points += 30;
      if (retard > r.retard) {
        contre.push(`en alerte ${retard} s après le début`);
        points -= 20;
      }
    } else contre.push("aucune alerte sur ce service");
    const x = changements.findLast((x) => x.service === c && x.t >= i.debut - HEURE && x.t <= i.fin);
    if (x && x.t <= i.debut) {
      pour.push(`changement ${i.debut - x.t} s avant : ${x.changement}`);
      points += 40;
    } else if (x) contre.push(`changement ${x.t - i.debut} s après : ${x.changement}`);
    return { service: c, points, pour, contre };
  }).sort((a, b) => b.points - a.points || alphabet(a.service, b.service));
}

/** Un geste écrit d'avance, pour une cause qui se détache. Sinon, la raison de ne rien proposer. */
function proposer(i, [premiere, seconde]) {
  if (seconde && premiere.points - seconde.points < r.marge) return { raison: `causes trop proches : ${premiere.service}, ${seconde.service}` };
  const b = runbooks.find((b) => b.service === premiere.service && i.services.get(b.service)?.has(b.alerte));
  return b ? { outil: b.outil, cible: b.service, runbook: b.nom } : { raison: `aucun runbook pour ${premiere.service}` };
}

const bilan = () => [{
  incidents: incidents.map((i, n) => {
    const c = causes(i);
    return { incident: n + 1, debut: i.debut, fin: i.fin, ouvert: maintenant - i.fin <= r.fenetre, alertes: i.alertes, services: [...i.services.keys()].sort(alphabet), causes: c.slice(0, r.causes), action: proposer(i, c) };
  }),
  silence,
}];

// ---- Les événements ----
function traiter(ligne) {
  let o;
  try {
    o = JSON.parse(ligne);
  } catch {
    throw new Erreur("illisible");
  }
  const genre = o && typeof o === "object" && ["mesure", "alerte", "changement", "bilan"].find((g) => Object.hasOwn(o, g));
  if (!genre) throw new Erreur("genre inconnu");
  if (genre === "bilan") return bilan();
  if (typeof o[genre] !== "string" || !o[genre]) throw new Erreur(`champ invalide : ${genre}`);
  if (typeof o.service !== "string" || !services.has(o.service)) throw new Erreur("service inconnu");
  if (!Number.isSafeInteger(o.t) || o.t < 0) throw new Erreur("champ invalide : t");
  if (genre === "mesure" && typeof o.v !== "number") throw new Erreur("champ invalide : v");
  if (o.t < maintenant) throw new Erreur("temps en arrière");
  maintenant = o.t;
  if (genre === "mesure") return mesurer(o);
  if (genre === "alerte") alerter(o.service, o.alerte, o.t);
  else changements.push({ changement: o.changement, service: o.service, t: o.t });
  return [];
}

// Un paquet peut couper une ligne, et même un caractère : on découpe sur l'octet « \n », pas sur le texte.
let reste = Buffer.alloc(0), n = 0;
function recevoir(ligne) {
  n++;
  const texte = ligne.toString("utf8");
  if (!texte.trim()) return "";
  let reponses;
  try {
    reponses = traiter(texte);
  } catch (e) {
    if (!(e instanceof Erreur)) throw e;
    reponses = [{ erreur: `ligne ${n} : ${e.message}` }];
  }
  return reponses.map((x) => JSON.stringify(x) + "\n").join("");
}
for await (const paquet of process.stdin) {
  const tout = Buffer.concat([reste, paquet]);
  let debut = 0, sortie = "";
  for (let i; (i = tout.indexOf(10, debut)) >= 0; debut = i + 1) sortie += recevoir(tout.subarray(debut, i));
  reste = tout.subarray(debut);
  if (sortie) process.stdout.write(sortie);
}
if (reste.length) process.stdout.write(recevoir(reste));
