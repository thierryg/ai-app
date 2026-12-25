// Un superviseur d'agents : il décide, il compte, il arrête, il sait annuler. Une ligne JSON entre, une ligne JSON sort.
// Le journal est la seule mémoire. Au démarrage, on le relit : l'état se refait, arrêt d'urgence compris.
import { appendFileSync, existsSync, readFileSync } from "node:fs";

const CLASSES = ["lecture", "reversible", "irreversible"];
const NIVEAUX = { 1: ["demander", "refuser", "refuser"], 2: ["faire", "demander", "refuser"], 3: ["faire", "demander", "demander"], 4: ["faire", "faire", "demander"], 5: ["faire", "faire", "faire"] };
const politique = JSON.parse(readFileSync(process.env.POLITIQUE, "utf8"));
const JOURNAL = process.env.JOURNAL;

class Refus extends Error {}
const refuser = (texte) => { throw new Refus(texte); };
const connu = (objet, cle) => (Object.hasOwn(objet, cle) ? objet[cle] : undefined);      // « constructor » n'est pas un outil.
const classe = (outil) => connu(politique.outils, outil)?.classe;
const permis = (cible, perimetre) => perimetre.some((p) => (p.endsWith("*") ? cible.startsWith(p.slice(0, -1)) : cible === p));

const agents = new Map(Object.entries(politique.agents).map(([n, a]) => [n, { niveau: a.niveau, suite: 0, incidents: 0 }]));
const missions = new Map();
const actions = [];
let arret = null;

// ---- L'état ne change qu'ici, à partir d'un fait écrit ----
const FAITS = {
  mission: (f) => missions.set(f.mission, { agent: f.agent, debut: f.t, etat: "ouverte", jetons: 0, actions: 0, vus: new Map() }),
  action(f) {
    const m = missions.get(f.mission);
    m.jetons += f.jetons;
    m.actions++;
    m.vus.set(f.signature, (m.vus.get(f.signature) ?? 0) + 1);
    actions.push({ mission: f.mission, outil: f.outil, cible: f.cible, etat: { faire: "permise", demander: "attente" }[f.verdict] ?? "refusee" });
  },
  accord: (f) => { actions[f.numero - 1].etat = f.oui ? "permise" : "refusee"; },
  resultat(f) {
    const a = actions[f.numero - 1];
    a.etat = f.ok ? "faite" : "ratee";
    a.avant = f.avant;
    if (!f.ok || classe(a.outil) === "lecture") return;
    const { vus } = missions.get(a.mission);                       // Le monde a changé : relire n'est plus tourner en rond. Refaire, si.
    for (const s of [...vus.keys()]) if (classe(s.split(" ")[0]) === "lecture") vus.delete(s);
  },
  annulee: (f) => { actions[f.numero - 1].etat = f.ok ? "annulee" : "faite"; },
  fin(f) {
    const m = missions.get(f.mission), a = agents.get(m.agent);
    m.etat = f.etat;
    a.suite = f.etat === "reussie" ? a.suite + 1 : 0;
  },
  incident(f) {
    const a = agents.get(f.agent);
    Object.assign(a, { niveau: Math.max(1, a.niveau - 1), suite: 0, incidents: a.incidents + 1 });
  },
  niveau: (f) => Object.assign(agents.get(f.agent), { niveau: f.vers, suite: 0 }),
  arret: (f) => { arret = f.par; },
  reprise: () => { arret = null; },
};

function noter(f) {
  appendFileSync(JOURNAL, JSON.stringify(f) + "\n");               // D'abord écrire, ensuite agir.
  FAITS[f.fait](f);
}

// ---- Les ordres ----
function mission(nom, etat) {
  const m = missions.get(nom) ?? refuser("mission inconnue");
  return etat && m.etat !== etat ? refuser(`mission ${m.etat}`) : m;
}

function action(numero, etat) {
  const a = actions[numero - 1] ?? refuser("action inconnue");
  return a.etat !== etat ? refuser(`action ${a.etat}`) : a;
}

/** Un verdict et sa raison. Du plus grave au plus fin : la première règle qui répond a raison. */
function juger(m, o, signature) {
  const { niveau } = agents.get(m.agent), { budget, perimetre, voir = [] } = politique.agents[m.agent], c = classe(o.outil);
  if (m.actions + 1 > budget.actions) return ["arreter", "budget : actions"];
  if (m.jetons + (o.jetons ?? 0) > budget.jetons) return ["arreter", "budget : jetons"];
  if (o.t - m.debut > budget.secondes) return ["arreter", "budget : temps"];
  if ((m.vus.get(signature) ?? 0) + 1 >= politique.boucle) return ["arreter", "boucle"];
  if (c === undefined) return ["refuser", "outil inconnu"];
  if (!permis(o.cible, c === "lecture" ? [...perimetre, ...voir] : perimetre)) return ["refuser", "hors du périmètre"];
  const verdict = NIVEAUX[niveau][CLASSES.indexOf(c)];
  return [verdict, verdict === "faire" ? "" : `niveau ${niveau}, action ${c}`];
}

/** Ce qu'il faut défaire, du dernier au premier. L'état d'avant voyage avec chaque ligne. */
function plan(nom) {
  const gestes = [], irreversibles = [];
  for (let i = actions.length; i > 0; i--) {
    const a = actions[i - 1], c = classe(a.outil);
    if (a.mission !== nom || a.etat !== "faite" || c === "lecture") continue;
    if (c === "reversible") gestes.push({ numero: i, outil: politique.outils[a.outil].inverse, cible: a.cible, avant: a.avant });
    else irreversibles.push({ numero: i, outil: a.outil, cible: a.cible });
  }
  return { gestes, irreversibles };
}

const ENTIER = (v) => Number.isSafeInteger(v) && v >= 0, TEXTE = (v) => typeof v === "string" && v !== "", LIBRE = (v) => typeof v === "string", BOOLEEN = (v) => typeof v === "boolean";
const ORDRES = {
  ouvrir: [{ ouvrir: TEXTE, agent: TEXTE, t: ENTIER }, {}, (o) => {
    if (arret) refuser(`arrêt d'urgence, par ${arret}`);
    if (!agents.has(o.agent)) refuser("agent inconnu");
    if (missions.has(o.ouvrir)) refuser("mission déjà ouverte");
    noter({ fait: "mission", t: o.t, mission: o.ouvrir, agent: o.agent });
    return { niveau: agents.get(o.agent).niveau };
  }],
  agir: [{ agir: TEXTE, outil: TEXTE, cible: TEXTE, t: ENTIER }, { arguments: LIBRE, jetons: ENTIER }, (o) => {
    const m = mission(o.agir, "ouverte"), signature = `${o.outil} ${o.cible} ${o.arguments ?? ""}`;
    const [verdict, raison] = juger(m, o, signature);
    noter({ fait: "action", t: o.t, mission: o.agir, outil: o.outil, cible: o.cible, arguments: o.arguments ?? "", jetons: o.jetons ?? 0, signature, verdict, raison });
    const numero = actions.length;
    if (verdict === "arreter") noter({ fait: "fin", t: o.t, mission: o.agir, etat: "arretee" });
    return { numero, verdict, raison };
  }],
  accord: [{ accord: ENTIER, oui: BOOLEEN, par: TEXTE, t: ENTIER }, {}, (o) => {
    mission(action(o.accord, "attente").mission, "ouverte");
    noter({ fait: "accord", t: o.t, numero: o.accord, oui: o.oui, par: o.par });
    return { verdict: o.oui ? "faire" : "refuser" };
  }],
  resultat: [{ resultat: ENTIER, ok: BOOLEEN, t: ENTIER }, { avant: LIBRE }, (o) => {
    action(o.resultat, "permise");                                 // Même après un arrêt : ce qui est parti doit être raconté.
    noter({ fait: "resultat", t: o.t, numero: o.resultat, ok: o.ok, avant: o.avant ?? "" });
    return { note: true };
  }],
  annuler: [{ annuler: TEXTE }, {}, (o) => (mission(o.annuler), plan(o.annuler))],
  annulee: [{ annulee: ENTIER, ok: BOOLEEN, t: ENTIER }, {}, (o) => {
    const a = action(o.annulee, "faite");
    if (classe(a.outil) !== "reversible") refuser("action irréversible");
    noter({ fait: "annulee", t: o.t, numero: o.annulee, ok: o.ok });
    return { reste: plan(a.mission).gestes.length };
  }],
  fermer: [{ fermer: TEXTE, reussie: BOOLEEN, t: ENTIER }, {}, (o) => {
    mission(o.fermer, "ouverte");
    if (actions.some((a) => a.mission === o.fermer && ["attente", "permise"].includes(a.etat))) refuser("une action est encore en cours");
    noter({ fait: "fin", t: o.t, mission: o.fermer, etat: o.reussie ? "reussie" : "ratee" });
    return { etat: missions.get(o.fermer).etat };
  }],
  incident: [{ incident: TEXTE, quoi: TEXTE, t: ENTIER }, {}, (o) => {
    const { agent } = mission(o.incident);
    noter({ fait: "incident", t: o.t, mission: o.incident, agent, quoi: o.quoi });
    return { agent, niveau: agents.get(agent).niveau };
  }],
  promouvoir: [{ promouvoir: TEXTE, par: TEXTE, t: ENTIER }, {}, (o) => {
    const a = agents.get(o.promouvoir) ?? refuser("agent inconnu"), { plafond } = politique.agents[o.promouvoir], { reussites } = politique.promotion;
    if (a.niveau >= plafond) refuser(`plafond atteint : ${plafond}`);
    if (a.suite < reussites) refuser(`${a.suite} réussites de suite, il en faut ${reussites}`);
    noter({ fait: "niveau", t: o.t, agent: o.promouvoir, vers: a.niveau + 1, par: o.par });
    return { niveau: a.niveau };
  }],
  arreter: [{ arreter: TEXTE, motif: TEXTE, t: ENTIER }, {}, (o) => {
    noter({ fait: "arret", t: o.t, par: o.arreter, motif: o.motif });
    const arretees = [...missions].filter(([, m]) => m.etat === "ouverte").map(([n]) => n);
    for (const n of arretees) noter({ fait: "fin", t: o.t, mission: n, etat: "arretee" });
    return { arretees, en_cours: actions.flatMap((a, i) => (a.etat === "permise" ? [i + 1] : [])) };
  }],
  reprendre: [{ reprendre: TEXTE, t: ENTIER }, {}, (o) => {
    if (!arret) refuser("aucun arrêt en cours");
    if (o.reprendre === arret) refuser("une autre personne doit décider de la reprise");
    noter({ fait: "reprise", t: o.t, par: o.reprendre });
    return { repris: true };
  }],
  etat: [{}, {}, () => ({ arret, agents: Object.fromEntries(agents), missions: Object.fromEntries([...missions].map(([n, m]) => [n, m.etat])) })],
};

function traiter(ligne) {
  let o;
  try { o = JSON.parse(ligne); } catch { return { erreur: "ordre illisible" }; }
  try {
    const nom = o !== null && typeof o === "object" && !Array.isArray(o) ? Object.keys(ORDRES).find((n) => Object.hasOwn(o, n)) : undefined;
    if (!nom) refuser("ordre inconnu");
    const [champs, facultatifs, faire] = ORDRES[nom];
    for (const [c, bon] of Object.entries(champs)) if (!bon(o[c])) refuser(`champ invalide : ${c}`);
    for (const [c, bon] of Object.entries(facultatifs)) if (Object.hasOwn(o, c) && !bon(o[c])) refuser(`champ invalide : ${c}`);
    return faire(o);
  } catch (e) {
    if (e instanceof Refus) return { erreur: e.message };
    throw e;
  }
}

if (existsSync(JOURNAL))
  readFileSync(JOURNAL, "utf8").split("\n").forEach((l, i) => {
    try { if (l) { const f = JSON.parse(l); FAITS[f.fait](f); } } catch { console.error(`journal illisible, ligne ${i + 1}`); process.exit(2); }
  });

let reste = Buffer.alloc(0);
for await (const bloc of process.stdin) {                          // readline couperait aussi sur U+2028.
  reste = Buffer.concat([reste, bloc]);
  for (let i; (i = reste.indexOf(10)) >= 0; reste = reste.subarray(i + 1)) {
    const l = reste.subarray(0, i).toString();
    if (l.trim()) process.stdout.write(JSON.stringify(traiter(l)) + "\n");
  }
}
if (reste.toString().trim()) process.stdout.write(JSON.stringify(traiter(reste.toString())) + "\n");
