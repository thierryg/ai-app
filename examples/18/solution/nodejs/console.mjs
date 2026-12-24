// Console d'un agent : le flux AG-UI 1.0, les accords, et le registre des décisions.   node console.mjs PORT
import { createHash, randomUUID } from 'node:crypto';
import fs from 'node:fs';
import http from 'node:http';
import path from 'node:path';

const VERSION = '1.0', TOURS_MAX = 8, CORPS_MAX = 200_000, IDENTIFIANT = /^[A-Za-z0-9_-]{1,64}$/;
const DECISION = { type: 'object', properties: { approved: { type: 'boolean' }, empreinte: { type: 'string' },
  motif: { type: 'string' }, editedArgs: { type: 'object' } }, required: ['approved'] };
const CONSIGNE = "Vous aidez l'équipe d'exploitation. Lisez avant de proposer. Appelez les outils pour agir : une personne "
  + 'donnera son accord si nécessaire. Un refus est définitif : ne reproposez pas la même action. Répondez en deux phrases.';

class Refus extends Error { constructor(code, raison) { super(raison); this.code = code; } }
class Annule extends Error {}
const estObjet = (x) => x !== null && typeof x === 'object' && !Array.isArray(x);
const canon = (x) => Array.isArray(x) ? `[${x.map(canon).join(',')}]`
  : estObjet(x) ? `{${Object.keys(x).sort().map((c) => `${JSON.stringify(c)}:${canon(x[c])}`).join(',')}}` : JSON.stringify(x);
const sha256 = (x) => createHash('sha256').update(x).digest('hex');
const numero = () => randomUUID().replaceAll('-', '');

class Monde {
  static async ouvrir(base) {
    const m = new Monde();
    const contrats = await (await fetch(`${base}/outils`)).json();
    return Object.assign(m, { base, effet: new Map(contrats.map((c) => [c.function.name, c.effet])),
      outils: contrats.map((c) => ({ type: 'function', function: c.function })) });
  }

  async poster(chemin, objet, entetes = {}) {
    const r = await fetch(this.base + chemin, { method: 'POST', body: JSON.stringify(objet), signal: AbortSignal.timeout(30_000),
      headers: { 'Content-Type': 'application/json', ...entetes } });
    return [r.status, await r.json()];
  }

  // Ce qui va se passer, et l'empreinte de ce que la personne aura sous les yeux.
  async apercu(outil, args) {
    const [code, vu] = await this.poster('/apercu', { outil, arguments: args });
    if (code !== 200) throw new Refus(422, vu.erreur);
    return [vu, sha256(canon([outil, args, vu]))];
  }
}

// Un fichier où l'on ajoute seulement. Chaque ligne contient l'empreinte de la précédente.
class Registre {
  constructor(chemin) {
    this.chemin = chemin;
    this.precedent = '0'.repeat(64);
    if (fs.existsSync(chemin)) {
      const lignes = fs.readFileSync(chemin, 'utf8').split('\n').filter(Boolean);
      if (lignes.length) this.precedent = sha256(lignes.at(-1));
    }
  }

  noter(faits) { // Synchrone, exprès : rien d'autre ne s'exécute avant que la décision soit sur le disque.
    const ligne = canon({ le: new Date().toISOString(), precedent: this.precedent, ...faits });
    const f = fs.openSync(this.chemin, 'a');
    try { fs.writeSync(f, `${ligne}\n`); fs.fsyncSync(f); } finally { fs.closeSync(f); }
    this.precedent = sha256(ligne);
  }
}

// Une conversation. Une seule exécution à la fois.
class Fil {
  constructor(ident, dossier) {
    Object.assign(this, { ident, fichier: path.join(dossier, `${ident}.json`), actif: false, stop: false, coupure: null, ouverts: [],
      lecteurs: new Set(), messages: [], etat: { tour: 0, lectures: [], actions: [] }, attente: {}, evenements: [], reprise: null });
    if (fs.existsSync(this.fichier)) Object.assign(this, JSON.parse(fs.readFileSync(this.fichier, 'utf8')));
  }

  garder() {
    const { messages, etat, attente, evenements, reprise } = this;
    fs.writeFileSync(`${this.fichier}.tmp`, JSON.stringify({ messages, etat, attente, evenements, reprise }));
    fs.renameSync(`${this.fichier}.tmp`, this.fichier);
  }

  prevenir() { for (const lecteur of [...this.lecteurs]) lecteur(); }

  emettre(type, champs = {}) {
    this.evenements.push({ type, timestamp: Date.now(), ...champs, metadata: { seq: this.evenements.length } });
    this.prevenir();
  }

  ouvrir(type, fin, champs) {
    this.emettre(type, champs);
    this.ouverts.push([fin, Object.fromEntries(Object.entries(champs).filter(([c]) => ['messageId', 'toolCallId', 'stepName'].includes(c)))]);
  }

  fermer() { this.emettre(...this.ouverts.pop()); }

  modifier(op, chemin, value) {
    const cle = chemin.split('/')[1];
    if (op === 'add') this.etat[cle].push(value); else this.etat[cle] = value;
    this.emettre('STATE_DELTA', { delta: [{ op, path: chemin, value }] });
  }
}

class Console {
  static async ouvrir(env) {
    fs.mkdirSync(env.DOSSIER, { recursive: true });
    return Object.assign(new Console(), { dossier: env.DOSSIER, monde: await Monde.ouvrir(env.MONDE_URL), fils: new Map(),
      registre: new Registre(path.join(env.DOSSIER, 'audit.jsonl')), jetons: new Map(Object.entries(JSON.parse(env.JETONS))),
      delai: Number(env.DELAI_ACCORD ?? 900), seuil: Number(env.SEUIL ?? 0), modele: env.LLM_BASE_URL,
      nom: env.LLM_MODEL ?? 'modele', cle: env.LLM_API_KEY ?? '' });
  }

  fil(ident, creer = false) {
    if (typeof ident !== 'string' || !IDENTIFIANT.test(ident)) throw new Refus(400, 'threadId : lettres, chiffres, - et _, 64 au plus');
    if (!this.fils.has(ident)) {
      if (!creer && !fs.existsSync(path.join(this.dossier, `${ident}.json`))) throw new Refus(404, 'conversation inconnue');
      this.fils.set(ident, new Fil(ident, this.dossier));
    }
    return this.fils.get(ident);
  }

  // Aucun « await » dans cette méthode : un seul des deux clics peut donc trouver la porte ouverte.
  demander(entree, qui) {
    if (!estObjet(entree) || !Array.isArray(entree.messages) || typeof entree.runId !== 'string' || !IDENTIFIANT.test(entree.runId)) {
      throw new Refus(400, 'threadId, runId et messages sont obligatoires');
    }
    const reprise = entree.resume ?? [];
    if (!Array.isArray(reprise) || !reprise.every(estObjet)) throw new Refus(400, "resume : une liste d'objets");
    exiger(qui, reprise.length ? 'approuver' : 'demander');
    let question = null, decisions = [];
    if (!reprise.length) question = derniereQuestion(entree.messages);
    const fil = this.fil(entree.threadId, true), attend = Object.keys(fil.attente).length > 0;
    if (reprise.length) {
      if (canon(reprise) === fil.reprise) return fil; // Le même envoi, une seconde fois : on montre l'exécution déjà lancée.
      if (!attend || fil.actif) throw new Refus(409, 'rien à décider : une décision a déjà été prise');
      decisions = lireDecisions(fil, reprise);
      fil.reprise = canon(reprise);
    } else if (fil.actif || attend) {
      throw new Refus(409, fil.actif ? 'une exécution est en cours' : 'une décision est attendue');
    }
    Object.assign(fil, { actif: true, stop: false, evenements: [], ouverts: [] });
    this.derouler(fil, entree.runId, question, decisions, qui.nom);
    return fil;
  }

  async derouler(fil, runId, question, decisions, qui) {
    if (question !== null) fil.messages.push({ id: numero(), role: 'user', content: question });
    fil.par = qui;
    fil.usage = { inputTokens: 0, outputTokens: 0, totalTokens: 0 };
    fil.emettre('RUN_STARTED', { threadId: fil.ident, runId, protocolVersion: VERSION });
    fil.emettre('MESSAGES_SNAPSHOT', { messages: [...fil.messages] });
    fil.emettre('STATE_SNAPSHOT', { snapshot: structuredClone(fil.etat) });
    const fin = { threadId: fil.ident, runId };
    try {
      for (const { a, accord, args, motif } of decisions) { // D'abord écrire toutes les décisions. Ensuite agir.
        this.registre.noter({ genre: 'décision', fil: fil.ident, appel: a.appel, outil: a.outil, propose: a.arguments, arguments: args,
          accord, motif, par: qui, vu: a.apercu.resume });
      }
      const attente = await this.boucler(fil, decisions);
      fil.attente = Object.fromEntries(attente.map((a) => [a.id, a]));
      const outcome = attente.length ? { type: 'interrupt', interrupts: attente.map(interruption) } : { type: 'success' };
      fil.emettre('RUN_FINISHED', { ...fin, outcome, usage: [fil.usage] });
    } catch (erreur) { // Rien ne doit laisser la page attendre pour toujours.
      while (fil.ouverts.length) fil.fermer();
      solder(fil);
      if (erreur instanceof Annule || fil.stop) {
        fil.emettre('RUN_FINISHED', { ...fin, outcome: { type: 'cancelled' }, usage: [fil.usage] });
      } else {
        console.error('exécution en échec :', erreur.message);
        fil.emettre('RUN_ERROR', { message: erreur instanceof Refus ? erreur.message : 'le modèle ou un outil ne répond pas', code: 'execution' });
      }
    }
    try { fil.garder(); } finally { fil.actif = false; fil.prevenir(); }
  }

  async boucler(fil, decisions) {
    if (decisions.length) {
      fil.ouvrir('STEP_STARTED', 'STEP_FINISHED', { stepName: 'décisions' });
      const encore = [];
      let refus = false;
      for (const d of decisions) { // Dans l'ordre voulu par l'agent : la suite dépend peut-être du début.
        encore.push(refus && d.accord ? this.demande(d.a, 'Une action prévue juste avant a été refusée. ') : await this.appliquer(fil, d));
        refus ||= !d.accord;
      }
      fil.fermer();
      if (encore.some(Boolean)) return encore.filter(Boolean);
    }
    for (let i = 0; i < TOURS_MAX; i++) {
      fil.modifier('replace', '/tour', fil.etat.tour + 1);
      fil.ouvrir('STEP_STARTED', 'STEP_FINISHED', { stepName: 'réflexion' });
      const appels = await this.interroger(fil);
      fil.fermer();
      if (!appels.length) return [];
      fil.ouvrir('STEP_STARTED', 'STEP_FINISHED', { stepName: 'outils' });
      const attente = [];
      for (const appel of appels) attente.push(await this.traiter(fil, appel));
      fil.fermer();
      if (attente.some(Boolean)) return attente.filter(Boolean);
    }
    throw new Refus(500, `arrêt après ${TOURS_MAX} tours`);
  }

  // Lit, agit selon la règle, ou rend une demande d'accord.
  async traiter(fil, appel) {
    if (fil.stop) throw new Annule();
    const outil = appel.function.name;
    let args, apercu, empreinte;
    try {
      args = JSON.parse(appel.function.arguments);
      if (!estObjet(args) || !this.monde.effet.has(outil)) throw new Refus(422, 'outil ou arguments inconnus');
      if (!this.monde.effet.get(outil)) {
        fil.modifier('add', '/lectures/-', [outil, ...Object.values(args).map(String)].join(' '));
        return rendre(fil, appel.id, canon((await this.monde.poster(`/outils/${encodeURIComponent(outil)}`, args))[1]));
      }
      [apercu, empreinte] = await this.monde.apercu(outil, args);
    } catch (erreur) {
      if (!(erreur instanceof Refus || erreur instanceof SyntaxError)) throw erreur;
      return rendre(fil, appel.id, canon({ erreur: erreur instanceof Refus ? erreur.message : 'arguments illisibles' }));
    }
    const a = { appel: appel.id, outil, arguments: args, apercu, empreinte };
    if (apercu.reversible && apercu.touches <= this.seuil) {
      this.registre.noter({ genre: 'décision', fil: fil.ident, appel: a.appel, outil, propose: args, arguments: args, accord: true,
        motif: "réversible, personne n'est touché", par: 'règle', vu: apercu.resume });
      return this.agir(fil, a, args, apercu);
    }
    return this.demande(a);
  }

  demande(a, prevenir = '') { return { ...a, id: numero(), expire: Date.now() + this.delai * 1000, prevenir }; }

  async appliquer(fil, { a, accord, args, motif, empreinte }) {
    if (fil.stop) throw new Annule();
    if (!accord) {
      fil.modifier('add', '/actions/-', { outil: a.outil, issue: 'refusée' });
      return rendre(fil, a.appel, canon({ refuse_par: fil.par, motif, conseil: "Rien n'a été fait. Ne reproposez pas cette action." }));
    }
    let apercu, actuelle;
    try {
      [apercu, actuelle] = await this.monde.apercu(a.outil, args);
    } catch (erreur) {
      if (!(erreur instanceof Refus)) throw erreur;
      return this.demande(a, `Modification impossible : ${erreur.message}. `);
    }
    if (actuelle !== empreinte) { // La personne a dit oui à autre chose que ce qui se passerait.
      return this.demande({ ...a, arguments: args, apercu, empreinte: actuelle }, 'La situation a changé. ');
    }
    return this.agir(fil, a, args, apercu);
  }

  async agir(fil, a, args, apercu) {
    const essayer = () => this.monde.poster('/actions', { outil: a.outil, arguments: args, version: apercu.version }, { 'Idempotency-Key': a.appel });
    // Réponse perdue : la même clé rend la même réponse, sans agir deux fois.
    let [code, resultat] = await essayer().catch(essayer).catch(() => {
      this.registre.noter({ genre: 'inconnu', fil: fil.ident, appel: a.appel, outil: a.outil });
      throw new Refus(502, `${a.outil} : résultat inconnu, vérifiez avant de recommencer`);
    });
    if (code === 409) {
      const [nouveau, empreinte] = await this.monde.apercu(a.outil, args);
      return this.demande({ ...a, arguments: args, apercu: nouveau, empreinte }, 'La situation a changé. ');
    }
    this.registre.noter({ genre: 'résultat', fil: fil.ident, appel: a.appel, outil: a.outil, resultat });
    fil.modifier('add', '/actions/-', { outil: a.outil, issue: code === 200 ? 'faite' : 'en échec' });
    if (canon(args) !== canon(a.arguments)) resultat = { ...resultat, modifie_par_la_personne: args };
    return rendre(fil, a.appel, canon(resultat));
  }

  // Relaie la réponse du modèle morceau par morceau. Rend les appels d'outils complets.
  async interroger(fil) {
    if (fil.stop) throw new Annule();
    fil.coupure = new AbortController();
    const messageId = numero(), appels = new Map();
    let texte = '', fini = false, complet = false;
    const lire = (morceau) => {
      if (morceau.usage) {
        fil.usage.inputTokens += morceau.usage.prompt_tokens;
        fil.usage.outputTokens += morceau.usage.completion_tokens;
        fil.usage.totalTokens = fil.usage.inputTokens + fil.usage.outputTokens;
      }
      const delta = morceau.choices?.[0]?.delta ?? {};
      if (delta.content) {
        if (!texte) fil.ouvrir('TEXT_MESSAGE_START', 'TEXT_MESSAGE_END', { messageId, role: 'assistant' });
        texte += delta.content;
        fil.emettre('TEXT_MESSAGE_CONTENT', { messageId, delta: delta.content });
      }
      for (const partie of delta.tool_calls ?? []) {
        if (!appels.has(partie.index)) {
          if (texte || appels.size) fil.fermer(); // On ferme ce qui précède avant d'ouvrir autre chose.
          const appel = { id: numero(), type: 'function', function: { name: partie.function.name, arguments: '' } };
          appels.set(partie.index, appel);
          fil.ouvrir('TOOL_CALL_START', 'TOOL_CALL_END', { toolCallId: appel.id, toolCallName: appel.function.name, parentMessageId: messageId });
        }
        if (partie.function.arguments) {
          appels.get(partie.index).function.arguments += partie.function.arguments;
          fil.emettre('TOOL_CALL_ARGS', { toolCallId: appels.get(partie.index).id, delta: partie.function.arguments });
        }
      }
    };
    try {
      const reponse = await fetch(`${this.modele}/chat/completions`, { method: 'POST', signal: fil.coupure.signal,
        headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${this.cle}` },
        body: JSON.stringify({ model: this.nom, temperature: 0, stream: true, stream_options: { include_usage: true }, tools: this.monde.outils,
          messages: [{ role: 'system', content: CONSIGNE }, ...fil.messages.map(pourModele)] }) });
      if (!reponse.ok) throw new Error(`modèle : code ${reponse.status}`);
      let reste = '';
      const decodeur = new TextDecoder();
      for await (const octets of reponse.body) {
        const lignes = (reste + decodeur.decode(octets, { stream: true })).split('\n');
        reste = lignes.pop();
        for (const ligne of lignes.filter((l) => l.startsWith('data:'))) {
          const donnee = ligne.slice(5).trim();
          if (donnee === '[DONE]') fini = true; else lire(JSON.parse(donnee));
        }
      }
      if (!fini) throw new Error('réponse du modèle coupée');
      if (fil.stop) throw new Annule();
      if (texte || appels.size) fil.fermer();
      complet = true;
    } finally {
      const gardes = complet ? [...appels.values()] : []; // Un appel coupé en deux ne sera jamais exécuté.
      if (texte || gardes.length) fil.messages.push({ id: messageId, role: 'assistant', content: texte, ...(gardes.length && { toolCalls: gardes }) });
    }
    return [...appels.values()];
  }

  annuler(fil) {
    if (!fil.actif) throw new Refus(409, 'aucune exécution en cours');
    fil.stop = true;
    fil.coupure?.abort(); // Fermer la connexion arrête aussi le calcul du modèle.
  }
}

function exiger(qui, droit) {
  if (!qui.droits.includes(droit)) throw new Refus(403, `droit nécessaire : ${droit}`);
}

// Le client envoie tout l'historique. On n'en croit que la dernière phrase : le reste est déjà chez nous.
function derniereQuestion(messages) {
  const dernier = messages.at(-1), texte = dernier?.role === 'user' && typeof dernier.content === 'string' ? dernier.content.trim() : '';
  if (!texte || texte.length > 4000) throw new Refus(400, 'le dernier message doit être une question, 4000 caractères au plus');
  return texte;
}

function lireDecisions(fil, reprise) {
  const connues = new Map(reprise.map((r) => [r.interruptId, r]));
  const manquantes = Object.keys(fil.attente).filter((n) => !connues.has(n));
  if (manquantes.length) throw new Refus(422, `sans réponse : ${manquantes.join(', ')}`);
  return Object.values(fil.attente).map((a) => {
    const { status, payload: p } = connues.get(a.id);
    if (status === 'cancelled') return { a, accord: false, args: a.arguments, motif: 'abandon' };
    if (Date.now() >= a.expire) throw new Refus(410, 'cette demande a expiré : abandonnez-la');
    if (status !== 'resolved' || !estObjet(p) || typeof p.approved !== 'boolean' || typeof (p.motif ?? '') !== 'string' || !estObjet(p.editedArgs ?? {})) {
      throw new Refus(422, 'réponse attendue : approved, et selon le cas empreinte, motif, editedArgs');
    }
    if (p.approved && typeof p.empreinte !== 'string') throw new Refus(422, "un accord porte l'empreinte de l'aperçu affiché");
    return { a, accord: p.approved, args: p.editedArgs ?? a.arguments, motif: (p.motif ?? '').slice(0, 300), empreinte: p.empreinte };
  });
}

function interruption(a) {
  return { id: a.id, reason: 'tool_call', message: a.prevenir + a.apercu.resume, toolCallId: a.appel, responseSchema: DECISION,
    expiresAt: new Date(a.expire).toISOString(), metadata: { 'ag-ui:tool-execution': 'server', outil: a.outil, arguments: a.arguments,
      touches: a.apercu.touches, reversible: a.apercu.reversible, empreinte: a.empreinte } };
}

// Un appel sans résultat rendrait la conversation illisible pour le modèle.
function solder(fil) {
  fil.attente = {};
  const faits = new Set(fil.messages.filter((m) => m.role === 'tool').map((m) => m.toolCallId));
  for (const appel of fil.messages.flatMap((m) => m.toolCalls ?? []).filter((a) => !faits.has(a.id))) {
    fil.messages.push({ id: numero(), role: 'tool', toolCallId: appel.id, content: 'arrêté avant la fin, résultat inconnu' });
  }
}

function rendre(fil, toolCallId, content) {
  const id = numero();
  fil.messages.push({ id, role: 'tool', toolCallId, content });
  fil.emettre('TOOL_CALL_RESULT', { messageId: id, toolCallId, content, role: 'tool' });
}

const pourModele = (m) => m.role === 'tool' ? { role: 'tool', tool_call_id: m.toolCallId, content: m.content }
  : { role: m.role, content: m.content, ...(m.toolCalls && { tool_calls: m.toolCalls }) };

const FICHIERS = { '/': ['page.html', 'text/html; charset=utf-8'], '/page.mjs': ['page.mjs', 'text/javascript'], '/vue.mjs': ['vue.mjs', 'text/javascript'] };

function repondre(res, code, corps, genre = 'application/json') {
  const octets = Buffer.isBuffer(corps) ? corps : Buffer.from(JSON.stringify(corps));
  res.writeHead(code, { 'Content-Type': genre, 'Content-Length': octets.length, 'X-Content-Type-Options': 'nosniff',
    'Content-Security-Policy': "default-src 'self'; style-src 'unsafe-inline'; frame-ancestors 'none'" }).end(octets);
}

async function lireCorps(req) {
  const longueur = Number(req.headers['content-length'] ?? NaN);
  if (!(longueur <= CORPS_MAX)) throw new Refus(413, `corps absent ou supérieur à ${CORPS_MAX} octets`);
  const bouts = [];
  for await (const bout of req) bouts.push(bout);
  try { return JSON.parse(Buffer.concat(bouts).toString() || 'null'); } catch { throw new Refus(400, 'JSON illisible'); }
}

// Tout depuis le début de l'exécution, puis la suite. Un retardataire voit exactement la même chose que les autres.
function diffuser(res, fil) {
  const evenements = fil.evenements; // Cette exécution-là, même si une autre commence ensuite.
  let rang = 0;
  res.writeHead(200, { 'Content-Type': 'text/event-stream', 'Cache-Control': 'no-store', 'X-Accel-Buffering': 'no', Connection: 'close' });
  const vivant = setInterval(() => res.write(': toujours la\n\n'), 15_000);
  const avancer = () => {
    while (rang < evenements.length) res.write(`data: ${JSON.stringify(evenements[rang++])}\n\n`);
    if (fil.evenements !== evenements || !fil.actif) { quitter(); res.end(); }
  };
  const quitter = () => { clearInterval(vivant); fil.lecteurs.delete(avancer); };
  fil.lecteurs.add(avancer);
  res.on('close', quitter); // Le lecteur est parti. L'exécution, elle, continue.
  avancer();
}

async function router(c, page, req, res) {
  const { method, url } = req;
  if (method === 'GET' && page && Object.hasOwn(FICHIERS, url)) return repondre(res, 200, fs.readFileSync(path.join(page, FICHIERS[url][0])), FICHIERS[url][1]);
  if (method === 'GET' && url === '/sante') return repondre(res, 200, { etat: 'ok' });
  const corps = method === 'POST' ? await lireCorps(req) : null;
  const qui = c.jetons.get((req.headers.authorization ?? '').replace(/^Bearer /, ''));
  if (!qui) throw new Refus(401, 'jeton absent ou inconnu');
  exiger(qui, 'lire');
  if (method === 'GET' && url === '/audit') {
    return repondre(res, 200, fs.existsSync(c.registre.chemin) ? fs.readFileSync(c.registre.chemin) : Buffer.alloc(0), 'application/x-ndjson');
  }
  const [, ident, annuler] = /^\/fils\/([^/]+)(\/annuler)?$/.exec(url) ?? [];
  if (method === 'GET' && ident && !annuler) return diffuser(res, c.fil(ident));
  if (method === 'POST' && annuler) {
    exiger(qui, 'demander');
    c.annuler(c.fil(ident));
    return repondre(res, 202, { etat: 'arrêt demandé' });
  }
  if (method === 'POST' && url === '/agent') return diffuser(res, c.demander(corps, qui));
  if (method === 'POST' && url === '/apercu') {
    exiger(qui, 'approuver');
    if (!estObjet(corps) || !estObjet(corps.arguments) || !c.monde.effet.get(corps.outil)) throw new Refus(400, 'attendu : outil, arguments');
    const [apercu, empreinte] = await c.monde.apercu(corps.outil, corps.arguments);
    return repondre(res, 200, { ...apercu, empreinte });
  }
  throw new Refus(404, 'adresse inconnue');
}

const console_ = await Console.ouvrir(process.env);
const serveur = http.createServer((req, res) => {
  router(console_, process.env.PAGE, req, res).catch((erreur) => {
    if (!(erreur instanceof Refus)) console.error(erreur);
    if (res.headersSent) return res.destroy();
    if (erreur.code === 413) res.setHeader('Connection', 'close');
    repondre(res, erreur instanceof Refus ? erreur.code : 502, { erreur: erreur instanceof Refus ? erreur.message : 'un service ne répond pas' });
  });
});
serveur.listen(Number(process.argv[2]), process.env.ADRESSE ?? '127.0.0.1', () => console.log(`console prête sur le port ${serveur.address().port}`));
