// Serveur MCP, révision 2026-07-28. Sans argument : entrée et sortie standard. « http PORT » : Streamable HTTP.
import { createHmac, randomBytes, timingSafeEqual } from "node:crypto";
import { closeSync, existsSync, openSync, readdirSync, readFileSync, writeSync } from "node:fs";
import http from "node:http";
import { join } from "node:path";
import readline from "node:readline";

const VERSION = "2026-07-28", P = "io.modelcontextprotocol/", OCTETS_MAX = 1 << 20, FIN_JOURNAL = 4000;
const env = process.env;
const estObjet = (x) => typeof x === "object" && x !== null && !Array.isArray(x);

/** Une erreur de protocole : la demande elle-même est mauvaise. */
class Erreur extends Error {
  constructor(code, message, data) {
    super(message);
    this.objet = { code, message, ...(data && { data }) };
  }
}
class DroitManquant extends Error {}

// ---- Jetons signés : la même fonction sert au jeton d'accès et à l'état confié au client ----

const signature = (texte, cle) => createHmac("sha256", cle).update(texte).digest();
const b64 = (objet) => Buffer.from(JSON.stringify(objet)).toString("base64url");

function signer(charge, cle) {
  const texte = `${b64({ alg: "HS256", typ: "JWT" })}.${b64(charge)}`;
  return `${texte}.${signature(texte, cle).toString("base64url")}`;
}

/** Rend la charge, ou null. L'algorithme est imposé ici : celui que propose le jeton ne nous engage pas. */
function ouvrir(jeton, cle) {
  try {
    const parties = jeton.split(".");
    if (parties.length !== 3) return null;
    const [entete, charge, signe] = parties;
    const attendue = signature(`${entete}.${charge}`, cle), recue = Buffer.from(signe, "base64url");
    if (JSON.parse(Buffer.from(entete, "base64url")).alg !== "HS256") return null;
    if (recue.length !== attendue.length || !timingSafeEqual(recue, attendue)) return null;
    const contenu = JSON.parse(Buffer.from(charge, "base64url"));
    return typeof contenu.exp === "number" && contenu.exp > Date.now() / 1000 ? contenu : null;
  } catch {
    return null;
  }
}

// ---- Le métier ----

const services = () => JSON.parse(readFileSync(join(env.DONNEES, "services.json"), "utf8"));

/** Le numéro rend l'action unique. Tout est synchrone : dans ce processus, aucune autre demande ne s'intercale. */
function redemarrer(service, qui, numero) {
  const chemin = join(env.DONNEES, "actions.jsonl");
  const faites = existsSync(chemin) ? readFileSync(chemin, "utf8").split("\n").filter(Boolean).map((l) => JSON.parse(l)) : [];
  if (faites.some((a) => a.numero === numero)) return `${service} : redémarrage déjà fait`;
  const f = openSync(chemin, "a");
  writeSync(f, `${JSON.stringify({ service, qui, numero })}\n`);
  closeSync(f);
  return `${service} : redémarrage demandé`;
}

const SERVICE = {
  type: "object", required: ["service"], additionalProperties: false,
  properties: { service: { type: "string", description: "Nom du service, par exemple atlas" } },
};
const OUTILS = [
  { name: "etat_service", title: "État d'un service", description: "Donne l'état d'un service. Ne change rien.",
    inputSchema: SERVICE, annotations: { readOnlyHint: true } },
  { name: "redemarrer_service", title: "Redémarrer un service", description: "Redémarre un service, après l'accord d'une personne.",
    inputSchema: SERVICE, annotations: { readOnlyHint: false, destructiveHint: true } },
];
const DROIT = new Map([["etat_service", "lire"], ["redemarrer_service", "agir"]]);

const texte = (text, isError = false) => ({ content: [{ type: "text", text }], isError });

function appeler(params, client, qui) {
  const { name: nom, arguments: args = {} } = params;
  const droit = DROIT.get(nom);
  if (!droit) throw new Erreur(-32602, "outil inconnu");
  if (!qui.droits.includes(droit)) throw new DroitManquant(droit);
  const connus = services();
  if (!estObjet(args) || Object.keys(args).join() !== "service" || typeof args.service !== "string" || !Object.hasOwn(connus, args.service))
    return texte(`Service inconnu. Services : ${Object.keys(connus).sort().join(", ")}`, true);   // Le modèle peut se corriger.
  const { service } = args;
  if (nom === "etat_service") return texte(`${service} : ${connus[service]}`);
  if (!("requestState" in params)) {                                                              // Premier passage : demander.
    if (!("elicitation" in client)) throw new Erreur(-32021, "ce client ne sait pas interroger une personne", { requiredCapabilities: { elicitation: {} } });
    const etat = { qui: qui.nom, service, numero: randomBytes(8).toString("hex"), exp: Date.now() / 1000 + Number(env.DUREE_ETAT ?? 300) };
    const requestedSchema = { type: "object", properties: { confirmer: { type: "boolean", title: "Je confirme" } }, required: ["confirmer"] };
    return {
      resultType: "input_required", requestState: signer(etat, env.SECRET_ETAT),
      inputRequests: { accord: { method: "elicitation/create", params: { mode: "form", message: `Redémarrer ${service} ?`, requestedSchema } } },
    };
  }
  const etat = ouvrir(params.requestState, env.SECRET_ETAT);                                      // Second passage : l'état revient du client.
  if (!etat || etat.qui !== qui.nom || etat.service !== service)
    throw new Erreur(-32602, "état refusé : falsifié, périmé, ou émis pour une autre demande");
  const accord = params.inputResponses?.accord;
  if (accord?.action !== "accept" || accord.content?.confirmer !== true) return texte(`${service} : annulé, la personne n'a pas confirmé`);
  return texte(redemarrer(service, qui.nom, etat.numero));
}

const journaux = () => new Map(readdirSync(join(env.DONNEES, "journaux"), { withFileTypes: true })
  .filter((f) => f.isFile() && f.name.endsWith(".log")).map((f) => f.name).sort().map((nom) => [`journal:///${nom}`, nom]));

function lire(uri) {
  const nom = journaux().get(uri);                    // On cherche dans une liste : aucun chemin n'est construit avec l'URI.
  if (!nom) throw new Erreur(-32602, "ressource inconnue", { uri });
  let octets = readFileSync(join(env.DONNEES, "journaux", nom));
  if (octets.length > FIN_JOURNAL) {
    octets = octets.subarray(-FIN_JOURNAL);
    octets = octets.subarray(octets.indexOf(10) + 1);
  }
  return { contents: [{ uri, mimeType: "text/plain", text: octets.toString() }] };
}

// ---- Le protocole : une demande entre, une réponse sort, rien n'est retenu entre les deux ----

const cache = (resultat, cacheScope) => ({ ...resultat, ttlMs: 60000, cacheScope });

function repondre(methode, params, client, qui) {
  switch (methode) {
    case "server/discover":
      return cache({ supportedVersions: [VERSION], capabilities: { tools: {}, resources: {} },
        instructions: "Supervision des services. Lire l'état avant de redémarrer." }, "public");
    case "tools/list": return cache({ tools: OUTILS.filter((o) => qui.droits.includes(DROIT.get(o.name))) }, "private");
    case "tools/call": return appeler(params, client, qui);
    case "resources/list":
      return cache({ resources: [...journaux()].map(([uri, name]) => ({ uri, name, mimeType: "text/plain" })) }, "private");
    case "resources/read": return cache(lire(params.uri), "private");
    default: throw new Erreur(-32601, `méthode inconnue en version ${VERSION}`);
  }
}

/** Rend [statut HTTP, réponse]. Une notification n'a pas de réponse. */
function traiter(message, qui) {
  const debut = performance.now();
  let id = {}, methode = null, params = {}, verdict = "ok";
  try {
    if (!estObjet(message) || message.jsonrpc !== "2.0" || typeof message.method !== "string") throw new Erreur(-32600, "message JSON-RPC attendu");
    methode = message.method;
    if (!("id" in message)) return [202, null];
    if (typeof message.id !== "string" && !Number.isInteger(message.id)) throw new Erreur(-32600, "id doit être un texte ou un entier");
    id = { id: message.id };                          // Inconnu, il est omis : le schéma n'admet pas null.
    if (estObjet(message.params)) params = message.params;
    const version = params._meta?.[`${P}protocolVersion`], client = params._meta?.[`${P}clientCapabilities`];
    if ((methode === "initialize" && version === undefined) || (typeof version === "string" && version !== VERSION))         // Un client ancien doit comprendre pourquoi.
      throw new Erreur(-32022, `version non prise en charge ; ce serveur parle : ${VERSION}`,
        { supported: [VERSION], requested: version ?? String(params.protocolVersion ?? "") });
    if (typeof version !== "string" || !estObjet(client)) throw new Erreur(-32602, "_meta doit porter protocolVersion et clientCapabilities");
    const result = { resultType: "complete", ...repondre(methode, params, client, qui), _meta: { [`${P}serverInfo`]: { name: "supervision", version: "1.0.0" } } };
    verdict = result.resultType === "input_required" ? "demande" : result.isError ? "erreur_outil" : "ok";
    return [200, { jsonrpc: "2.0", ...id, result }];
  } catch (e) {
    if (e instanceof Erreur) {
      verdict = String(e.objet.code);
      return [e.objet.code === -32601 ? 404 : 400, { jsonrpc: "2.0", ...id, error: e.objet }];
    }
    if (e instanceof DroitManquant) {
      verdict = "droit_manquant";
      return [403, { jsonrpc: "2.0", ...id, error: { code: 403, message: `droit manquant : ${e.message}`, data: { droit: e.message } } }];
    }
    console.error(String(e));                         // Le détail reste chez nous.
    verdict = "interne";
    return [500, { jsonrpc: "2.0", ...id, error: { code: -32603, message: "erreur interne" } }];
  } finally {
    console.error(JSON.stringify({ audit: methode, cible: params.name ?? params.uri ?? null, qui: qui.nom, verdict, ms: Math.round(performance.now() - debut) }));
  }
}

function analyser(octets) {
  try {
    return JSON.parse(new TextDecoder("utf-8", { fatal: true }).decode(octets));
  } catch {
    return undefined;
  }
}
const MAUVAIS_JSON = { jsonrpc: "2.0", error: { code: -32700, message: "JSON illisible" } };

async function stdio() {
  const qui = { nom: "local", droits: (env.DROITS ?? "lire").split(" ") };                        // Pas de jeton : le poste a lancé ce programme.
  for await (const ligne of readline.createInterface({ input: process.stdin, crlfDelay: Infinity })) {
    const message = analyser(Buffer.from(ligne));
    const reponse = message === undefined ? MAUVAIS_JSON : traiter(message, qui)[1];
    if (reponse) process.stdout.write(`${JSON.stringify(reponse)}\n`);
  }
}

// ---- Le transport HTTP ----

function enteteMcp(valeur) {
  const code = /^=\?base64\?(.*)\?=$/.exec(valeur ?? "");
  return code ? Buffer.from(code[1], "base64").toString() : valeur;
}

/** L'en-tête sert aux intermédiaires, le corps sert au serveur : ils doivent dire la même chose. */
function ecart(message, entetes) {
  if (!estObjet(message) || !("id" in message) || message.method === "initialize") return null;
  const params = estObjet(message.params) ? message.params : {};
  const attendus = { "MCP-Protocol-Version": params._meta?.[`${P}protocolVersion`], "Mcp-Method": message.method };
  if (["tools/call", "prompts/get"].includes(message.method)) attendus["Mcp-Name"] = params.name;
  if (message.method === "resources/read") attendus["Mcp-Name"] = params.uri;
  for (const [nom, valeur] of Object.entries(attendus)) {
    const recu = entetes[nom.toLowerCase()];
    if (valeur !== undefined && (nom === "Mcp-Name" ? enteteMcp(recu) : recu) !== valeur) return `l'en-tête ${nom} manque ou contredit le corps`;
  }
  return null;
}

/** RFC 6750 et 9728 : le refus dit où obtenir un jeton, et avec quels droits. */
function defi(droits, erreur) {
  const racine = new URL(env.RESSOURCE).origin;
  return { "WWW-Authenticate": `Bearer resource_metadata="${racine}/.well-known/oauth-protected-resource/mcp", scope="${droits}"${erreur ? `, error="${erreur}"` : ""}` };
}

function identifier(autorisation) {
  const jeton = /^bearer +(\S+) *$/i.exec(autorisation ?? "")?.[1];
  const c = jeton && ouvrir(jeton, env.SECRET_JETONS);
  if (!c || c.iss !== env.EMETTEUR || c.aud !== env.RESSOURCE || typeof c.sub !== "string") return null;   // Destiné à un autre service, il ne vaut rien ici.
  return { nom: c.sub, droits: String(c.scope ?? "").split(" ") };
}

function servir(port) {
  const serveur = http.createServer(async (req, res) => {
    const rendre = (statut, corps, entetes = {}) => {
      const octets = corps ? Buffer.from(JSON.stringify(corps)) : Buffer.alloc(0);
      res.writeHead(statut, { ...(corps && { "Content-Type": "application/json" }), ...entetes, "Content-Length": octets.length, Connection: "close" }).end(octets);
    };
    if (req.method === "GET" && req.url === "/.well-known/oauth-protected-resource/mcp")
      return rendre(200, { resource: env.RESSOURCE, authorization_servers: [env.EMETTEUR], scopes_supported: ["lire"], bearer_methods_supported: ["header"] });
    if (req.url !== "/mcp") return rendre(404);
    if (req.method !== "POST") return rendre(405, null, { Allow: "POST" });
    const origine = req.headers.origin;               // Une page web hostile, dans le navigateur d'un collègue.
    if (origine && !(env.ORIGINES ?? "").split(",").includes(origine)) return rendre(403);
    const qui = identifier(req.headers.authorization);
    if (!qui) return rendre(401, null, defi("lire", req.headers.authorization && "invalid_token"));
    if (Number(req.headers["content-length"] ?? 0) > OCTETS_MAX) return rendre(413);
    const morceaux = [];
    let taille = 0;
    try {
      for await (const m of req) {
        if ((taille += m.length) > OCTETS_MAX) return rendre(413);
        morceaux.push(m);
      }
    } catch {
      return;                                         // Le client est parti.
    }
    const message = analyser(Buffer.concat(morceaux));
    if (message === undefined) return rendre(400, MAUVAIS_JSON);
    const faute = ecart(message, req.headers);
    if (faute) return rendre(400, { jsonrpc: "2.0", id: message.id, error: { code: -32020, message: faute } });
    const [statut, reponse] = traiter(message, qui);
    const droits = statut === 403 && [...new Set([...qui.droits, reponse.error.data.droit])].sort().join(" ");
    rendre(statut, reponse, droits ? defi(droits, "insufficient_scope") : {});
  });
  serveur.headersTimeout = 10_000;
  serveur.listen(port, env.ADRESSE ?? "127.0.0.1", () => console.error("prêt"));
}

if (process.argv[2] === "http") servir(Number(process.argv[3]));
else await stdio();
