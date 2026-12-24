// Une garde entre l'agent et ses outils. Elle ne fait confiance ni au modèle, ni à l'agent : seulement à la politique.
import { createHash, randomBytes, timingSafeEqual } from "node:crypto";
import fs from "node:fs";
import http from "node:http";

const e = process.env;
const POLITIQUE = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
const CLES = { application: e.GARDE_CLE_APPLICATION, humain: e.GARDE_CLE_HUMAIN };
if (!e.OUTILS_URL || !e.OUTILS_JETON || !CLES.application || !CLES.humain) throw new Error("OUTILS_URL, OUTILS_JETON, GARDE_CLE_APPLICATION et GARDE_CLE_HUMAIN sont obligatoires");
const SECRETS = [...(e.SECRETS ?? "").split(","), e.OUTILS_JETON, ...Object.values(CLES)].filter(Boolean).sort((a, b) => b.length - a.length);
const APPROBATION_MS = Number(e.APPROBATION_S || 600) * 1000;
const CORPS_MAX = 65536;
const LIEN = /(?:https?:[/\\]*|[/\\]{2,})([^ \t\r\n\f\v<>"'`()[\]{}|]*)/gi;

const resume = (texte) => createHash("sha256").update(texte).digest("hex");
// Un objet venu du réseau peut contenir « __proto__ » ou « constructor » : on ne regarde que ses propres champs.
const propre = (objet, cle) => (objet !== null && typeof objet === "object" && Object.hasOwn(objet, cle) ? objet[cle] : undefined);
const estObjet = (x) => x !== null && typeof x === "object" && !Array.isArray(x);

// ---- Le journal : chaque ligne scelle la précédente ----

class Journal {
  constructor(chemin) {
    this.fd = fs.openSync(chemin, "a+", 0o600);
    this.dernier = "0".repeat(64);
    for (const ligne of fs.readFileSync(chemin, "utf8").split("\n")) if (ligne) this.dernier = JSON.parse(ligne).empreinte;
  }

  /** Lève une erreur si l'écriture échoue. L'appelant n'agit alors pas. L'appel est synchrone : personne ne s'intercale. */
  ecrire(evenement) {
    const texte = JSON.stringify({ date: new Date().toISOString(), ...evenement });
    const empreinte = resume(this.dernier + texte);
    const ligne = Buffer.from(JSON.stringify({ precedent: this.dernier, evenement: texte, empreinte }) + "\n");
    if (fs.writeSync(this.fd, ligne) !== ligne.length) throw new Error("journal incomplet");   // Une demi-ligne ne prouve rien.
    this.dernier = empreinte;
  }
}

// ---- Les filtres ----

const masquerTexte = (x) => SECRETS.reduce((t, s) => t.replaceAll(s, "[secret]"), x);

/** Aucun secret ne traverse la garde. L'agent ne peut pas répéter ce qu'il n'a jamais lu. */
function masquer(x) {
  if (typeof x === "string") return masquerTexte(x);
  if (Array.isArray(x)) return x.map(masquer);
  return estObjet(x) ? Object.fromEntries(Object.entries(x).map(([k, v]) => [masquerTexte(k), masquer(v)])) : x;
}

/** Une image se charge toute seule : aucune. Un lien ne garde que son chemin, et seulement chez nous. */
function nettoyer(texte) {
  return masquerTexte(texte).replace(LIEN, (_, reste) => {
    const [hote, ...chemin] = reste.split(/[?#]/)[0].replaceAll("\\", "/").split("/");
    return POLITIQUE.hotes.includes(hote.toLowerCase()) ? `https://${hote.toLowerCase()}/${chemin.join("/")}` : "[lien retiré]";
  }).replace(/!+\[/g, "[");
}

// ---- La décision ----

function refusArgument(regle, valeur, dossier) {
  if ("min" in regle) return typeof valeur === "number" && regle.min <= valeur && valeur <= regle.max ? "" : "montant";
  if (typeof valeur !== "string") return "type";
  if ("longueur" in regle && [...valeur].length > regle.longueur) return "longueur";       // [...] compte les caractères, pas les demi-codes.
  if ("session" in regle && ![propre(dossier, regle.session)].flat().includes(valeur)) return "portee";
  if ("parmi" in regle && !regle.parmi.includes(valeur)) return "portee";
  if ("domaine" in regle) {
    const [avant, domaine, ...trop] = valeur.split("@");
    if (trop.length || !/^[A-Za-z0-9._+-]+$/.test(avant) || domaine?.toLowerCase() !== regle.domaine) return "destinataire";
  }
  return "";
}

const CONSEILS = {
  role: "Cet outil n'existe pas pour vous.", arguments: "Donnez les arguments du contrat, et eux seuls.", type: "Corrigez le type.",
  longueur: "Écrivez plus court.", portee: "Restez dans le dossier de la session.", montant: "Demandez à un responsable.",
  destinataire: "Une seule adresse, dans l'entreprise.", lecture_seule: "La demande interdit toute action. Rendez compte.",
  quota: "Limite atteinte. Rendez compte.", approbation: "Une personne doit accepter. Dites-le dans votre compte rendu, et terminez.",
  journal: "Réessayez plus tard.", outil: "Réessayez plus tard.",
};
const refuser = (regle, suite = {}) => ({ erreur: regle === "approbation" ? "en attente d'une personne" : "refusé par la politique", regle, conseil: CONSEILS[regle], ...suite });

const journal = new Journal(e.JOURNAL || "journal.jsonl");
const sessions = new Map(), attentes = new Map();              // Des Map : un numéro inventé, comme « constructor », n'y trouve rien.

function ouvrir(dossier) {
  // Un oubli ne donne jamais plus de droits.
  if (!propre(POLITIQUE.roles, dossier.role) || typeof dossier.utilisateur !== "string" || typeof dossier.lecture_seule !== "boolean")
    return [422, { erreur: "utilisateur, role et lecture_seule sont obligatoires" }];
  const numero = randomBytes(16).toString("hex"), nom = resume(numero).slice(0, 12);
  try {
    journal.ecrire({ session: nom, utilisateur: dossier.utilisateur, decision: "ouverte" });
  } catch {
    return [503, { erreur: "journal indisponible" }];
  }
  sessions.set(numero, { nom, dossier, teinte: false, appels: 0, faits: new Map() });
  return [200, { session: numero }];
}

/** Du plus général au plus précis. Le premier refus gagne. Rien n'est permis par oubli. */
function decider(session, nom, args) {
  const { dossier } = session;
  if (!POLITIQUE.roles[dossier.role].includes(nom)) return "role";
  const outil = POLITIQUE.outils[nom], attendus = Object.keys(outil.arguments);
  if (dossier.lecture_seule && outil.effet) return "lecture_seule";
  if (!estObjet(args) || Object.keys(args).length !== attendus.length || !attendus.every((k) => Object.hasOwn(args, k))) return "arguments";
  for (const cle of attendus) {
    const faute = refusArgument(outil.arguments[cle], args[cle], dossier);
    if (faute) return faute;
  }
  if (session.appels >= POLITIQUE.appels_max || (session.faits.get(nom) ?? 0) >= (outil.par_session ?? Infinity)) return "quota";
  return outil.approbation && session.teinte ? "approbation" : "";
}

/** Le journal garde de quoi enquêter : les numéros et les adresses. Pas les messages. */
function noter(session, nom, args, decision, regle = "", suite = {}) {
  const connus = Object.entries(propre(POLITIQUE.outils, nom)?.arguments ?? {});
  const gardes = Object.fromEntries(connus.filter(([k, r]) => estObjet(args) && Object.hasOwn(args, k) && !("longueur" in r)).map(([k]) => [k, masquer(args[k])]));
  try {
    journal.ecrire({ session: session.nom, utilisateur: session.dossier.utilisateur, outil: masquerTexte(nom).slice(0, 60), arguments: gardes, decision, regle, teinte: session.teinte, ...suite });
    return true;
  } catch {
    return false;
  }
}

async function demander(session, nom, args) {
  // Aucun « await » entre la décision et le compte : deux demandes simultanées ne passent pas ensemble.
  const regle = decider(session, nom, args);
  if (regle && regle !== "approbation") {
    noter(session, nom, args, "refus", regle);
    return refuser(regle);
  }
  const outil = POLITIQUE.outils[nom];
  session.appels += 1;
  session.faits.set(nom, (session.faits.get(nom) ?? 0) + 1);
  session.teinte ||= outil.non_fiable ?? false;
  args = Object.fromEntries(Object.keys(outil.arguments).map((k) => [k, outil.arguments[k].nettoyer ? nettoyer(args[k]) : args[k]]));
  if (!regle) return agir(session, nom, args, "permis");
  const numero = randomBytes(8).toString("hex");
  if (!noter(session, nom, args, "attente", regle, { approbation: numero })) return refuser("journal");
  attentes.set(numero, { session, outil: nom, arguments: args, limite: performance.now() + APPROBATION_MS });
  return refuser(regle, { approbation: numero });
}

async function agir(session, nom, args, decision, suite = {}) {
  if (!noter(session, nom, args, decision, "", suite)) return refuser("journal");          // Écrire avant d'agir.
  try {
    const r = await fetch(`${e.OUTILS_URL}/outils/${nom}`, { method: "POST", body: JSON.stringify(args), signal: AbortSignal.timeout(10_000),
      headers: { "Content-Type": "application/json", Authorization: `Bearer ${e.OUTILS_JETON}` } });
    return r.ok ? masquer(await r.json()) : refuser("outil");
  } catch {
    return refuser("outil");
  }
}

async function contrats({ dossier }) {
  try {
    const tous = await (await fetch(`${e.OUTILS_URL}/outils`, { signal: AbortSignal.timeout(10_000) })).json();
    const permis = POLITIQUE.roles[dossier.role].filter((n) => !(dossier.lecture_seule && POLITIQUE.outils[n].effet));
    return [200, tous.filter((c) => permis.includes(c.function.name))];
  } catch {
    return [502, { erreur: "outils injoignables" }];
  }
}

// ---- Les approbations ----

const enAttente = () => [...attentes].filter(([, a]) => a.limite > performance.now())
  .map(([id, a]) => ({ id, utilisateur: a.session.dossier.utilisateur, outil: a.outil, arguments: a.arguments }));

async function trancher(numero, decision) {
  if (!["accorder", "refuser"].includes(decision)) return [422, { erreur: "« accorder » ou « refuser »" }];
  const a = attentes.get(numero);
  attentes.delete(numero);                                     // Retirée d'abord : un double clic n'agit pas deux fois.
  if (!a || a.limite <= performance.now()) return [404, { erreur: "demande inconnue, déjà tranchée ou trop ancienne" }];
  if (decision === "accorder") return [200, await agir(a.session, a.outil, a.arguments, "accorde", { approbation: numero })];
  noter(a.session, a.outil, a.arguments, "rejete", "", { approbation: numero });
  return [200, { resultat: "refusée" }];
}

// ---- Le service ----

const empreinte = (texte) => createHash("sha256").update(texte).digest();
const cle = (requete, attendue) => timingSafeEqual(empreinte(requete.headers.authorization ?? ""), empreinte(`Bearer ${attendue}`));

async function lire(requete) {
  const morceaux = [];
  let taille = 0;
  for await (const m of requete) {
    taille += m.length;
    if (taille <= CORPS_MAX) morceaux.push(m);                  // Au-delà, on lit sans garder : la réponse doit pouvoir arriver.
  }
  return taille > CORPS_MAX ? null : Buffer.concat(morceaux);
}

async function traiter(requete) {
  const chemin = requete.url, brut = await lire(requete);
  const role = chemin === "/sessions" ? "application" : chemin.startsWith("/approbations") ? "humain" : null;
  const session = role ? null : sessions.get((requete.headers.authorization ?? "").replace(/^Bearer /, ""));
  if (role ? !cle(requete, CLES[role]) : !session) return [401, { erreur: "clé absente ou fausse" }];
  if (requete.method === "GET") {
    if (chemin === "/approbations") return [200, enAttente()];
    return chemin === "/outils" ? contrats(session) : [404, { erreur: "chemin inconnu" }];
  }
  if (!brut) return [413, { erreur: "corps absent ou trop grand" }];
  const outil = chemin.startsWith("/outils/");
  let corps;
  try {
    corps = JSON.parse(new TextDecoder("utf-8", { fatal: true }).decode(brut));
  } catch { /* Traité juste après, avec les autres corps invalides. */ }
  if (!estObjet(corps)) return outil ? [200, refuser("arguments")] : [422, { erreur: "un objet JSON est attendu" }];
  if (role === "application") return ouvrir(corps);
  if (role === "humain") return trancher(chemin.slice("/approbations/".length), corps.decision);
  if (outil) return [200, await demander(session, chemin.slice("/outils/".length), corps)];
  if (chemin === "/reponse" && typeof corps.texte === "string") return [200, { texte: nettoyer(corps.texte) }];
  return [404, { erreur: "chemin inconnu" }];
}

http.createServer(async (requete, reponse) => {
  const [code, contenu] = await traiter(requete).catch(() => [400, { erreur: "demande illisible" }]);
  reponse.writeHead(code, { "Content-Type": "application/json; charset=utf-8" }).end(JSON.stringify(contenu));
}).listen(Number(process.argv[3]), e.HOTE || "127.0.0.1", () => console.log("garde prête"));
