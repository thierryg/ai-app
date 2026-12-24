// Une équipe d'agents en A2A 1.0. « agent PORT » : un spécialiste qui lit des journaux. « superviseur » : il répartit et rassemble.
import http from "node:http";
import https from "node:https";
import { createHash, randomUUID } from "node:crypto";
import { lstatSync, readdirSync, readFileSync } from "node:fs";
import { createInterface } from "node:readline";

const env = process.env, CONSIGNES = JSON.parse(readFileSync(env.CONSIGNES, "utf8")), NOM = env.NOM ?? "superviseur";
const VERSION = "1.0", RELAIS_MAX = 3, GARDEES = 500, OCTETS_MAX = 1 << 20;
const FINIS = ["COMPLETED", "FAILED", "CANCELED", "REJECTED"], ATTENTES = ["INPUT_REQUIRED", "AUTH_REQUIRED"];
const attendre = ms => new Promise(r => setTimeout(r, ms));

/** Rend { statut, objet }. « signal » coupe l'appel. */
function envoyer(url, corps, entetes = {}, delai = 60_000, signal) {
  return new Promise((bon, mauvais) => {
    const octets = corps === undefined ? undefined : Buffer.from(JSON.stringify(corps));
    const r = (url.startsWith("https:") ? https : http).request(url, { method: octets ? "POST" : "GET", agent: false, signal: signal ? AbortSignal.any([signal, AbortSignal.timeout(delai)]) : AbortSignal.timeout(delai),
      headers: { "Content-Type": "application/json", ...(octets && { "Content-Length": octets.length }), ...entetes } }, async reponse => {
      try {
        bon({ statut: reponse.statusCode, objet: JSON.parse(await lireCorps(reponse)) });
      } catch (e) { mauvais(e); }
    });
    r.on("error", mauvais);
    r.end(octets);
  });
}

async function lireCorps(flux) {
  const morceaux = [];
  let taille = 0;
  for await (const m of flux) {
    if ((taille += m.length) > OCTETS_MAX) throw new Error("corps trop long");
    morceaux.push(m);
  }
  return Buffer.concat(morceaux).toString("utf8");
}

/** Rend [réponse, jetons]. */
async function modele(consigne, texte, schema, signal) {
  const corps = { model: env.LLM_MODEL ?? "faux-llm-1", temperature: 0, max_tokens: 600, messages: [{ role: "system", content: consigne }, { role: "user", content: texte }],
    ...(schema && { response_format: { type: "json_schema", json_schema: { name: "reponse", strict: true, schema } } }) };
  const { statut, objet } = await envoyer(env.LLM_BASE_URL + "/chat/completions", corps, env.LLM_API_KEY ? { Authorization: `Bearer ${env.LLM_API_KEY}` } : {}, 300_000, signal);
  if (statut !== 200 || objet.choices[0].finish_reason !== "stop") throw new Error("réponse du modèle inutilisable");
  const contenu = objet.choices[0].message.content;
  return [schema ? JSON.parse(contenu) : contenu, objet.usage.total_tokens];
}

// ---------------- Le spécialiste ----------------

class Erreur extends Error {
  constructor(code, message, { raison, champ } = {}) {
    super(message);
    this.objet = { code, message };
    if (raison) this.objet.data = [{ "@type": "type.googleapis.com/google.rpc.ErrorInfo", reason: raison, domain: "a2a-protocol.org" }];
    if (champ) this.objet.data = [{ "@type": "type.googleapis.com/google.rpc.BadRequest", fieldViolations: [{ field: champ, description: message }] }];
  }
}
class Constat extends Error {}                                  // Un échec que l'on peut expliquer au client.

const journaux = () => readdirSync(env.JOURNAUX).filter(f => f.endsWith(".log") && lstatSync(`${env.JOURNAUX}/${f}`).isFile()).map(f => f.slice(0, -4)).sort();

function carte(url) {
  const services = journaux();
  return { name: NOM, description: `Lit les journaux de : ${services.join(", ")}. Rend la cause d'une panne, avec sa preuve. Ne répare rien.`, version: "1.0.0",
    supportedInterfaces: [{ url, protocolBinding: "JSONRPC", protocolVersion: VERSION }], capabilities: { streaming: false, pushNotifications: false },
    defaultInputModes: ["application/json", "text/plain"], defaultOutputModes: ["application/json"],
    securitySchemes: { jeton: { httpAuthSecurityScheme: { scheme: "Bearer" } } }, securityRequirements: [{ schemes: { jeton: { list: [] } } }],
    skills: [{ id: "enqueter", name: "Enquêter sur un service", description: "Cherche la cause d'une panne dans un journal.", tags: services.map(s => `service:${s}`),
      examples: services.length ? [JSON.stringify({ service: services[0] })] : [] }] };
}

let numero = 0;
class Tache {
  coupure = new AbortController(); veilleurs = [];
  constructor(qui, contexte) { this.id = randomUUID(); this.qui = qui; this.contexte = contexte; this.passer("SUBMITTED"); }
  passer(etat, texte) {
    Object.assign(this, { etat, texte, numero: ++numero, date: new Date().toISOString() });
    if ([...FINIS, ...ATTENTES].includes(etat)) this.veilleurs.splice(0).forEach(f => f());
  }
  stable() { return [...FINIS, ...ATTENTES].includes(this.etat) ? Promise.resolve() : new Promise(f => this.veilleurs.push(f)); }
  vue(artefacts = true) {
    return { id: this.id, contextId: this.contexte, status: { state: `TASK_STATE_${this.etat}`, timestamp: this.date,
      ...(this.texte && { message: { messageId: randomUUID(), role: "ROLE_AGENT", taskId: this.id, contextId: this.contexte, parts: [{ text: this.texte }] } }) },
      ...(artefacts && this.artefact && { artifacts: [this.artefact] }) };
  }
}

const taches = new Map(), messages = new Map(), file = [];      // Un seul fil d'exécution : pas de verrou, mais tout peut changer à chaque await.
let places = Number(env.PLACES ?? 2);

async function travailler(tache, service) {
  if (places > 0) places--; else await new Promise(f => file.push(f));
  try {
    if (tache.etat !== "SUBMITTED") return;
    tache.passer("WORKING");
    let fin = "COMPLETED", texte, artefact;
    try {
      const [rapport, jetons] = await enqueter(tache, service);
      artefact = { artifactId: "rapport", name: "rapport", parts: [{ data: rapport, mediaType: "application/json" }], metadata: { jetons } };
    } catch (e) { [fin, texte] = ["FAILED", e instanceof Constat ? e.message : "le modèle ne répond pas"]; }
    if (tache.etat !== "WORKING") return;                       // Annulée pendant le travail : le résultat arrive trop tard, on le jette.
    if (artefact) tache.artefact = artefact;
    tache.passer(fin, texte);
  } finally {
    const suivant = file.shift();
    if (suivant) suivant(); else places++;
  }
}

async function enqueter(tache, service) {
  const lignes = readFileSync(`${env.JOURNAUX}/${service}.log`, "utf8").trimEnd().split("\n");
  let total = 0, remarque = "";
  for (let essai = 0; essai < 2; essai++) {
    const [r, jetons] = await modele(CONSIGNES.lecteur, `### ${service}\n${lignes.map((x, n) => `${n + 1}| ${x}`).join("\n")}\n\nQuelle est la cause ?${remarque}`, CONSIGNES.schema_rapport, tache.coupure.signal);
    total += jetons;
    if (r.cause === "aucune") return [{ service, cause: "aucune", heure: null, preuve: null }, total];
    const preuve = lignes[r.ligne - 1];                         // Le modèle montre une ligne, le programme la recopie : rien ne s'invente.
    if (preuve) return [{ service, cause: r.cause, heure: preuve.split(" ", 1)[0], preuve }, total];
    remarque = ` Le numéro de ligne va de 1 à ${lignes.length}.`;
  }
  throw new Constat("aucune preuve : la ligne citée n'existe pas");
}

const estObjet = x => x !== null && typeof x === "object" && !Array.isArray(x);

function mienne(id, qui) {
  const tache = taches.get(id);
  if (!tache || tache.qui !== qui) throw new Erreur(-32001, "tâche inconnue", { raison: "TASK_NOT_FOUND" });   // « Pas à vous » et « n'existe pas » : la même réponse.
  return tache;
}

function accueillir(m, qui) {
  let tache;
  if (m.taskId) {
    tache = mienne(m.taskId, qui);
    if (m.contextId && m.contextId !== tache.contexte) throw new Erreur(-32602, "contextId ne correspond pas à cette tâche", { champ: "message.contextId" });
    if (tache.etat !== "INPUT_REQUIRED") throw new Erreur(-32004, "cette tâche n'attend pas de message", { raison: "UNSUPPORTED_OPERATION" });
  } else taches.set((tache = new Tache(qui, m.contextId || randomUUID())).id, tache);
  const trajet = Array.isArray(m.metadata?.trajet) ? m.metadata.trajet : [];
  if (trajet.includes(NOM) || trajet.length > RELAIS_MAX) {     // Je l'ai déjà eue en main : la reprendre serait tourner en rond.
    tache.passer("REJECTED", "boucle de délégation : " + trajet.join(" → "));
    return tache;
  }
  const connus = journaux();
  let service = m.parts.find(p => estObjet(p.data) && "service" in p.data)?.data.service;
  if (service === undefined) {
    const mots = m.parts.map(p => p.text ?? "").join(" ").toLowerCase().split(/[\s.,?]+/), nommes = connus.filter(s => mots.includes(s));
    if (nommes.length === 1) [service] = nommes;
  }
  if (service === undefined) tache.passer("INPUT_REQUIRED", "Quel service ? Je connais : " + connus.join(", "));
  else if (!connus.includes(service)) tache.passer("REJECTED", "service inconnu. Je connais : " + connus.join(", "));
  else { tache.passer("SUBMITTED"); travailler(tache, service); }
  return tache;
}

const METHODES = {
  async SendMessage({ message: m, configuration }, qui) {
    if (!estObjet(m) || typeof m.messageId !== "string" || !m.messageId) throw new Erreur(-32602, "message.messageId est obligatoire", { champ: "message.messageId" });
    if (m.role !== "ROLE_USER") throw new Erreur(-32602, "message.role doit valoir ROLE_USER", { champ: "message.role" });
    if (!Array.isArray(m.parts) || !m.parts.length || !m.parts.every(p => estObjet(p) && Object.keys(p).length)) throw new Erreur(-32602, "message.parts doit contenir au moins une partie", { champ: "message.parts" });
    if (m.parts.some(p => "raw" in p || "url" in p)) throw new Erreur(-32005, "cet agent lit du texte et du JSON, pas des fichiers", { raison: "CONTENT_TYPE_NOT_SUPPORTED" });
    const cle = JSON.stringify([qui, m.messageId]);
    let tache = messages.get(cle);                              // Le même message, renvoyé après une coupure : la même tâche.
    if (!tache) {
      messages.set(cle, tache = accueillir(m, qui));
      oublier();
    }
    if (!configuration?.returnImmediately) await tache.stable();
    return { task: tache.vue() };
  },
  GetTask: ({ id }, qui) => mienne(id, qui).vue(),
  CancelTask({ id }, qui) {
    const tache = mienne(id, qui);
    if (FINIS.includes(tache.etat)) throw new Erreur(-32002, "cette tâche est terminée", { raison: "TASK_NOT_CANCELABLE" });
    tache.passer("CANCELED");
    tache.coupure.abort();                                      // Couper l'appel au modèle : sinon il calcule, et se paie, pour rien.
    return tache.vue();
  },
  ListTasks({ pageSize = 50, pageToken = "", contextId, status, includeArtifacts }, qui) {
    if (!Number.isInteger(pageSize) || pageSize < 1 || pageSize > 100) throw new Erreur(-32602, "pageSize va de 1 à 100", { champ: "pageSize" });
    if (pageToken && !/^\d+$/.test(pageToken)) throw new Erreur(-32602, "pageToken inconnu", { champ: "pageToken" });
    const choix = [...taches.values()].filter(t => t.qui === qui && (!contextId || contextId === t.contexte) && (!status || status === "TASK_STATE_UNSPECIFIED" || status === `TASK_STATE_${t.etat}`)).sort((a, b) => b.numero - a.numero);
    const reste = pageToken ? choix.filter(t => t.numero < Number(pageToken)) : choix, page = reste.slice(0, pageSize);
    return { tasks: page.map(t => t.vue(includeArtifacts === true)), totalSize: choix.length, pageSize: page.length, nextPageToken: reste.length > pageSize ? String(page.at(-1).numero) : "" };
  },
};

function oublier() {
  const trop = [...taches.values()].filter(t => FINIS.includes(t.etat)).slice(0, Math.max(0, taches.size - GARDEES));
  for (const t of trop) taches.delete(t.id);
  if (trop.length) for (const [cle, t] of messages) if (trop.includes(t)) messages.delete(cle);
}

async function traiter(demande, version, qui) {
  let id = null;
  try {
    if (!estObjet(demande) || demande.jsonrpc !== "2.0" || typeof demande.method !== "string" || !["string", "number"].includes(typeof demande.id)) throw new Erreur(-32600, "demande JSON-RPC attendue");
    id = demande.id;
    const { method, params = {} } = demande;
    if (!estObjet(params)) throw new Erreur(-32602, "params doit être un objet");
    if (version !== VERSION) throw new Erreur(-32009, `version ${version || "0.3"} non prise en charge ; cet agent parle : ${VERSION}`, { raison: "VERSION_NOT_SUPPORTED" });   // Sans en-tête, la norme impose de lire « 0.3 ».
    if (Object.hasOwn(METHODES, method)) return { jsonrpc: "2.0", id, result: await METHODES[method](params, qui) };
    if (["SendStreamingMessage", "SubscribeToTask", "GetExtendedAgentCard"].includes(method)) throw new Erreur(-32004, "la carte de cet agent n'annonce pas cette capacité", { raison: "UNSUPPORTED_OPERATION" });
    if (/TaskPushNotificationConfigs?$/.test(method)) throw new Erreur(-32003, "cet agent n'envoie pas de notification", { raison: "PUSH_NOTIFICATION_NOT_SUPPORTED" });
    throw new Erreur(-32601, "méthode inconnue");
  } catch (e) {
    return { jsonrpc: "2.0", id, error: e instanceof Erreur ? e.objet : { code: -32603, message: "erreur interne" } };
  }
}

function servir(port) {
  const url = env.URL_PUBLIQUE ?? `http://127.0.0.1:${port}/a2a`, jetons = new Map(Object.entries(JSON.parse(env.JETONS)));
  http.createServer(async (q, r) => {
    const rendre = (statut, objet, entetes = {}) => r.writeHead(statut, { "Content-Type": "application/json", Connection: "close", ...entetes }).end(JSON.stringify(objet));
    if (q.method === "GET" && q.url === "/.well-known/agent-card.json") {                    // Publique : elle dit comment s'identifier, pas les secrets.
      const c = carte(url), ETag = `"${createHash("sha256").update(JSON.stringify(c)).digest("hex").slice(0, 16)}"`;
      return q.headers["if-none-match"] === ETag ? r.writeHead(304).end() : rendre(200, c, { "Cache-Control": "max-age=60", ETag });
    }
    if (q.method !== "POST" || q.url !== "/a2a") return rendre(404, { erreur: "chemin inconnu" });
    const qui = jetons.get(/^bearer (.+)$/i.exec(q.headers.authorization ?? "")?.[1]);
    if (!qui) return rendre(401, { erreur: "jeton attendu" }, { "WWW-Authenticate": "Bearer" });
    let texte, demande;
    try { texte = await lireCorps(q); } catch { return rendre(413, { erreur: "corps trop long" }); }
    try { demande = JSON.parse(texte); } catch { return rendre(200, { jsonrpc: "2.0", id: null, error: { code: -32700, message: "JSON illisible" } }); }
    rendre(200, await traiter(demande, (q.headers["a2a-version"] ?? "").trim(), qui));
  }).listen(port, env.ADRESSE ?? "127.0.0.1");
}

// ---------------- Le superviseur ----------------

class Refus extends Error {}
const raisonDe = e => e instanceof Refus ? e.message : "agent injoignable";

/** Rend l'adresse où parler, et les services connus. Une carte est un texte écrit par un autre : on la contrôle. */
async function decouvrir(base) {
  const { statut, objet: c } = await envoyer(base + "/.well-known/agent-card.json", undefined, {}, 5000);
  const choix = statut === 200 && c.supportedInterfaces?.find(i => i.protocolBinding === "JSONRPC" && i.protocolVersion === VERSION);
  if (!choix) throw new Refus("aucune interface JSON-RPC 1.0");
  if (new URL(choix.url).origin !== new URL(base).origin) throw new Refus("la carte désigne une autre machine");     // Sinon, notre jeton partirait chez un inconnu.
  return { nom: c.name, url: choix.url, services: c.skills.flatMap(s => s.tags).filter(t => t.startsWith("service:")).map(t => t.slice(8)) };
}

async function conduire(demande) {
  const fin = performance.now() + (demande.delai ?? 60) * 1000, suivi = [];
  let jetons = 0;

  async function appeler(url, method, params) {
    const { statut, objet: r } = await envoyer(url, { jsonrpc: "2.0", id: 1, method, params }, { Authorization: `Bearer ${env.JETON}`, "A2A-Version": VERSION }, 10_000);
    if (statut !== 200 || !r.result) throw new Refus(r.error?.message ?? `statut ${statut}`);
    return r.result;
  }

  async function deleguer(agent, service) {
    const envoi = { message: { messageId: randomUUID(), role: "ROLE_USER", parts: [{ data: { service }, mediaType: "application/json" }], metadata: { trajet: [NOM] } }, configuration: { returnImmediately: true } };
    let tache;
    try { tache = (await appeler(agent.url, "SendMessage", envoi)).task; } catch (e) {
      if (e instanceof Refus) throw e;
      tache = (await appeler(agent.url, "SendMessage", envoi)).task;                       // Même messageId au second essai : la tâche n'existera pas deux fois.
    }
    for (let attente = 50; ![...FINIS, ...ATTENTES].includes(tache.status.state.slice(11)); attente = Math.min(attente * 1.5, 1000)) {
      if (performance.now() >= fin) {
        await appeler(agent.url, "CancelTask", { id: tache.id });
        throw new Refus("délai dépassé, tâche annulée");
      }
      await attendre(attente);
      tache = await appeler(agent.url, "GetTask", { id: tache.id });
    }
    if (tache.status.state !== "TASK_STATE_COMPLETED") throw new Refus(tache.status.message?.parts?.[0]?.text ?? tache.status.state);
    const [rapport] = tache.artifacts;
    jetons += rapport.metadata?.jetons ?? 0;
    return rapport.parts[0].data;
  }

  /** Essaie chaque agent capable, l'un après l'autre. */
  async function confier(service, agents) {
    let raison = "aucun agent ne connaît ce service";
    for (const agent of agents.filter(a => a.services.includes(service))) {
      const debut = performance.now(), noter = resultat => suivi.push({ service, agent: agent.nom, resultat, ms: Math.round(performance.now() - debut) });
      try {
        const rapport = await deleguer(agent, service);
        if (rapport.service !== service) throw new Refus("rapport d'un autre service");
        noter("rapport reçu");
        return { rapport };
      } catch (e) { noter(raison = raisonDe(e)); }
      if (performance.now() >= fin) break;
    }
    return { raison };
  }

  async function planifier(connus) {
    if (!connus.length) return [];
    const schema = { type: "object", additionalProperties: false, required: ["services"], properties: { services: { type: "array", items: { type: "string", enum: connus } } } };
    try {
      const [plan, n] = await modele(CONSIGNES.plan, `Services : ${connus.join(", ")}\nDemande : ${demande.demande ?? ""}`, schema);
      jetons += n;
      const choisis = connus.filter(s => plan.services.includes(s));
      if (choisis.length) return choisis;
    } catch { /* Un plan vide ou perdu : on examine tout. */ }
    return connus;
  }

  const agents = (await Promise.all(JSON.parse(env.AGENTS).map(base => decouvrir(base).catch(e => void suivi.push({ agent: base, resultat: raisonDe(e) }))))).filter(Boolean);
  const services = demande.services ?? await planifier([...new Set(agents.flatMap(a => a.services))].sort());
  const resultats = await Promise.all(services.map(async s => [s, await confier(s, agents)]));
  const rapports = Object.fromEntries(resultats.filter(([, r]) => r.rapport).map(([s, r]) => [s, r.rapport]));
  const manquants = Object.fromEntries(resultats.filter(([, r]) => !r.rapport).map(([s, r]) => [s, r.raison]));
  const propres = Object.values(rapports).filter(r => !["aucune", "dependance"].includes(r.cause)).sort((a, b) => (a.heure < b.heure ? -1 : 1));   // Comparer des heures n'est pas un travail de modèle.
  const premiere = propres[0]?.service ?? null, faits = Object.keys(rapports).sort().map(s => `${s} : ${rapports[s].cause}${rapports[s].heure ? ` depuis ${rapports[s].heure}` : ""}`);
  const sans = Object.keys(manquants).length ? `Sans rapport : ${Object.keys(manquants).sort().join(", ")}.` : "";
  let texte = "";
  if (faits.length) try {                                       // Rien à résumer ? Un modèle inventerait.
    const [t, n] = await modele(CONSIGNES.synthese, `Demande : ${demande.demande ?? "bilan de la nuit"}\nRapports :\n${faits.join("\n")}\nPremière panne : ${premiere}\n${sans}`);
    [texte, jetons] = [t, jetons + n];
  } catch { texte = faits.join(" ; "); }                        // Sans modèle, les faits suffisent.
  return { etat: !faits.length ? "echec" : sans ? "partiel" : "complet", premiere, rapports, manquants, reponse: `${texte.trim()} ${sans}`.trim(), jetons, suivi };   // Le manque est écrit par le programme : le modèle pourrait l'oublier.
}

if (process.argv[2] === "agent") servir(Number(process.argv[3]));
else for await (const ligne of createInterface({ input: process.stdin })) console.log(JSON.stringify(await conduire(JSON.parse(ligne))));
