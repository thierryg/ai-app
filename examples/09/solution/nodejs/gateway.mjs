// Une petite gateway LLM : clés par équipe, quota, budget, repli, coûts. Usage : PORT=8100 node gateway.mjs config.json
import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";
import http from "node:http";

const TAILLE_MAX = 1024 * 1024;
const FAUTIVES = new Set([400, 404, 413, 422]); // La requête est fautive : elle le serait ailleurs aussi.

class Refus extends Error {
  constructor(code, genre, message, attente) {
    super(message);
    Object.assign(this, { code, genre, attente });
  }
}

if (process.argv.length !== 3) {
  console.error("Usage : PORT=8100 node gateway.mjs config.json");
  process.exit(2);
}
const config = JSON.parse(readFileSync(process.argv[2], "utf8"));
const jourUtc = () => new Date().toISOString().slice(0, 10);
const vierge = () => ({ jour: jourUtc(), depense: 0, requetes: 0, entree: 0, cache: 0, sortie: 0 });
const equipes = new Map(Object.entries(config.equipes).map(([nom, e]) => [e.cle_sha256, {
  nom, budget: Math.round(e.budget_jour * 1e9), parMinute: e.requetes_minute, modeles: e.modeles, arrivees: [], reserve: 0, ...vierge(),
}]));
const etats = new Map(); // Nom de la cible : échecs de suite et fin du repos.

// 1 $ par million de jetons = 1 000 nanodollars par jeton. Entiers exacts jusqu'à 9 millions de dollars.
const nano = (prix) => Math.round(prix * 1000);

function facturer(cible, usage) {
  const entree = usage?.prompt_tokens, sortie = usage?.completion_tokens;
  let cache = usage?.prompt_tokens_details?.cached_tokens ?? 0;
  if (![entree, sortie, cache].every((n) => Number.isSafeInteger(n) && n >= 0)) return null;
  cache = Math.min(cache, entree);
  return { entree, cache, sortie, cout: (entree - cache) * nano(cible.entree) + cache * nano(cible.cache) + sortie * nano(cible.sortie) };
}

function rafraichir(compte) {
  if (compte.jour !== jourUtc()) Object.assign(compte, vierge()); // Les réservations en cours survivent à minuit.
}

// Aucun « await » ici : Node.js ne peut pas intercaler une autre requête. C'est notre verrou.
function admettre(compte, montant) {
  const maintenant = performance.now();
  compte.arrivees = compte.arrivees.filter((t) => maintenant - t < 60_000);
  if (compte.arrivees.length >= compte.parMinute) {
    const attente = Math.max(1, 60 - Math.floor((maintenant - (compte.arrivees[0] ?? maintenant)) / 1000));
    throw new Refus(429, "quota", "trop de requêtes pour cette équipe", attente);
  }
  compte.arrivees.push(maintenant);
  rafraichir(compte);
  if (compte.depense + compte.reserve + montant > compte.budget)
    throw new Refus(402, "budget", "budget du jour insuffisant pour cette requête");
  compte.reserve += montant;
}

function identifier(requete) {
  const cle = (requete.headers.authorization ?? "").replace(/^Bearer /, "").trim();
  const compte = equipes.get(createHash("sha256").update(cle).digest("hex"));
  if (!compte) throw new Refus(401, "cle", "clé absente ou inconnue");
  return compte;
}

async function lire(requete) {
  const morceaux = [];
  let taille = 0;
  for await (const morceau of requete) {
    taille += morceau.length;
    if (taille > TAILLE_MAX) throw new Refus(413, "taille", "corps trop grand");
    morceaux.push(morceau);
  }
  return Buffer.concat(morceaux);
}

/** L'alias « auto » devient un alias réel, par une règle lisible. */
function choisir(demande, contenu) {
  if (!Object.hasOwn(config.routage ?? {}, demande)) return demande;
  const regle = config.routage[demande];
  const texte = typeof contenu === "string" ? contenu : JSON.stringify(contenu ?? null);
  const difficile = [...texte].length > regle.longueur || regle.mots.some((m) => texte.toLowerCase().includes(m));
  return difficile ? regle.difficile : regle.simple;
}

function preparer(compte, brut) {
  let corps;
  try { corps = JSON.parse(brut); } catch { corps = null; }
  const dernier = Array.isArray(corps?.messages) ? corps.messages.at(-1) : null;
  if (dernier === null || typeof dernier !== "object" || Array.isArray(dernier))
    throw new Refus(400, "requete", "JSON avec « model » et « messages » attendu");
  if (!compte.modeles.includes(corps.model)) throw new Refus(403, "modele", "modèle non autorisé pour cette équipe");
  if ((corps.n ?? 1) !== 1) throw new Refus(400, "requete", "« n » doit valoir 1"); // n = 50 : dépense multipliée par 50.
  const voulu = corps.max_completion_tokens ?? corps.max_tokens ?? config.sortie_max;
  if (!Number.isSafeInteger(voulu) || voulu < 1) throw new Refus(400, "requete", "« max_tokens » doit être un entier positif");
  delete corps.max_completion_tokens;
  corps.max_tokens = Math.min(voulu, config.sortie_max);
  if (corps.stream) corps.stream_options = { include_usage: true }; // Sans lui, un flux n'a pas de prix.
  return [corps, config.modeles[choisir(corps.model, dernier.content)]];
}

function noter(cible, reussi) {
  const etat = etats.get(cible.nom) ?? { echecs: 0, fin: 0 };
  etat.echecs = reussi ? 0 : etat.echecs + 1;
  if (etat.echecs >= config.echecs_max) etat.fin = performance.now() + config.repos_ms;
  etats.set(cible.nom, etat);
}

async function appeler(cible, corps) {
  const controle = new AbortController();
  const armer = () => setTimeout(() => controle.abort(), cible.delai_ms);
  let minuteur = armer();
  const garde = () => { clearTimeout(minuteur); minuteur = armer(); }; // Dans un flux, seul le silence est limité.
  const headers = { "Content-Type": "application/json" };
  if (cible.cle_env) headers.Authorization = `Bearer ${process.env[cible.cle_env] ?? ""}`;
  try {
    const reponse = await fetch(`${cible.url}/chat/completions`, {
      method: "POST", headers, signal: controle.signal, body: JSON.stringify({ ...corps, model: cible.modele }),
    });
    if (reponse.ok && corps.stream) return { cible, code: 200, flux: reponse.body, garde, finir: () => { clearTimeout(minuteur); controle.abort(); } };
    const contenu = Buffer.from(await reponse.arrayBuffer());
    if (FAUTIVES.has(reponse.status)) return { cible, code: reponse.status, contenu };
    if (!reponse.ok) return null; // 401 et 403 compris : c'est notre clé, pas celle du client.
    return { cible, code: 200, contenu, usage: JSON.parse(contenu).usage };
  } catch {
    return null;
  } finally {
    if (!corps.stream) clearTimeout(minuteur);
  }
}

async function essayer(cibles, corps, trace) {
  for (const cible of cibles) {
    if ((etats.get(cible.nom)?.fin ?? 0) > performance.now()) continue;
    trace.tentatives += 1;
    const relais = await appeler(cible, corps);
    noter(cible, relais !== null);
    if (relais) return relais;
  }
  throw new Refus(trace.tentatives ? 502 : 503, "fournisseurs", "aucun modèle disponible", 1);
}

function envoyer(reponse, code, contenu, entetes = {}) {
  reponse.writeHead(code, { "Content-Type": "application/json", "Content-Length": Buffer.byteLength(contenu), ...entetes });
  reponse.end(contenu);
}

function refuser(reponse, erreur) {
  if (!(erreur instanceof Refus)) { reponse.destroy(); return; }
  const entetes = { Connection: "close", ...(erreur.attente ? { "Retry-After": erreur.attente } : {}) };
  envoyer(reponse, erreur.code, JSON.stringify({ error: { type: erreur.genre, message: erreur.message } }), entetes);
}

/** Recopie le flux et retient le compteur au passage. Un morceau réseau peut couper une ligne en deux. */
async function relayer(reponse, relais) {
  let facture = null, reste = "";
  const decodeur = new TextDecoder();
  reponse.writeHead(200, { "Content-Type": "text/event-stream", "X-Fournisseur": relais.cible.nom });
  try {
    for await (const morceau of relais.flux) {
      relais.garde();
      if (reponse.destroyed) break;
      if (!reponse.write(morceau)) await new Promise((suite) => { reponse.once("drain", suite); reponse.once("close", suite); });
      const lignes = (reste + decodeur.decode(morceau, { stream: true })).split("\n");
      reste = lignes.pop();
      for (const ligne of lignes)
        if (ligne.startsWith("data: {") && ligne.includes('"usage"'))
          facture = facturer(relais.cible, JSON.parse(ligne.slice(6)).usage) ?? facture;
    }
  } catch { /* Des mots sont déjà partis : plus de repli possible. */ }
  relais.finir();
  reponse.end();
  return facture;
}

async function discuter(requete, reponse) {
  const debut = performance.now();
  const trace = { equipe: null, cible: null, statut: 0, tentatives: 0 };
  let compte = null, reserve = 0, facture = { entree: 0, cache: 0, sortie: 0, cout: 0 };
  try {
    compte = identifier(requete);
    trace.equipe = compte.nom;
    const brut = await lire(requete);
    const [corps, cibles] = preparer(compte, brut);
    // Au pire : un jeton par octet lu, la sortie maximale, et la cible la plus chère.
    const pire = Math.max(...cibles.map((c) => brut.length * nano(c.entree) + corps.max_tokens * nano(c.sortie)));
    admettre(compte, pire);
    reserve = pire;
    const relais = await essayer(cibles, corps, trace);
    trace.cible = relais.cible.nom;
    trace.statut = relais.code;
    if (relais.code === 200) facture.cout = reserve; // Si le compteur manque, la réservation est facturée.
    if (relais.flux) {
      facture = (await relayer(reponse, relais)) ?? facture;
    } else {
      if (relais.code === 200) facture = facturer(relais.cible, relais.usage) ?? facture;
      envoyer(reponse, relais.code, relais.contenu,
        { "X-Fournisseur": trace.cible, "X-Tentatives": trace.tentatives, "X-Cout": facture.cout });
    }
  } catch (erreur) {
    trace.statut = erreur.code ?? 0;
    refuser(reponse, erreur);
  } finally {
    if (compte) {
      compte.reserve -= reserve;
      compte.depense += facture.cout;
      compte.requetes += trace.statut === 200 ? 1 : 0;
      for (const cle of ["entree", "cache", "sortie"]) compte[cle] += facture[cle];
    }
    // Ni la clé, ni le texte : seulement de quoi expliquer la facture.
    console.log(JSON.stringify({ ...trace, ...facture, ms: Math.round(performance.now() - debut) }));
  }
}

const serveur = http.createServer((requete, reponse) => {
  if (requete.method === "GET" && requete.url === "/sante") return envoyer(reponse, 200, '{"etat": "ok"}');
  if (requete.method === "POST" && requete.url === "/v1/chat/completions") return discuter(requete, reponse);
  try {
    const compte = identifier(requete);
    if (requete.method !== "GET" || requete.url !== "/couts") throw new Refus(404, "chemin", "chemin inconnu");
    rafraichir(compte);
    const { nom: equipe, budget, depense, reserve, requetes, entree, cache, sortie } = compte;
    envoyer(reponse, 200, JSON.stringify({ equipe, budget, depense, reserve, requetes, entree, cache, sortie }));
  } catch (erreur) { refuser(reponse, erreur); }
});
serveur.listen(Number(process.env.PORT ?? 8100), process.env.HOTE ?? "127.0.0.1",
  () => console.log(`gateway prête sur le port ${serveur.address().port}`));
