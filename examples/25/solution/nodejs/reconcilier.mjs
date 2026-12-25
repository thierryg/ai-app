// Un petit opérateur GitOps : lire ce que l'on veut, regarder ce qui est, réduire l'écart. Puis recommencer.
import { createHash } from "node:crypto";
import { readdirSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { setTimeout as attendre } from "node:timers/promises";

const ETIQUETTE = "cursus/application", EMPREINTE = "cursus/empreinte", GARDER = "cursus/garder";
const SORTES = new Map([                                           // Dans l'ordre où on les applique.
  ["ConfigMap", ["v1", "/api/v1", "configmaps"]],
  ["Service", ["v1", "/api/v1", "services"]],
  ["Deployment", ["apps/v1", "/apis/apps/v1", "deployments"]],
]);
const NOM = /^[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?$/;
const CODES = { synchro: 0, ecart: 1, erreur: 1, invalide: 2, injoignable: 3 };

class Invalide extends Error {}
class Refus extends Error {}                                       // Le cluster a répondu, et il a dit non.

const estObjet = (x) => typeof x === "object" && x !== null && !Array.isArray(x);
const parOctets = (a, b) => Buffer.compare(Buffer.from(a), Buffer.from(b));
const note = (objet, genre, cle) => objet.metadata?.[genre]?.[cle];

class Cluster {
  constructor(base, espace) {
    this.base = base.replace(/\/+$/, "");
    this.espace = espace;
  }

  async appeler(methode, sorte, { nom = "", question = "", corps, genre = "application/json" } = {}) {
    const [, groupe, pluriel] = SORTES.get(sorte);
    const url = `${this.base}${groupe}/namespaces/${this.espace}/${pluriel}${nom && "/" + nom}${question}`;
    const r = await fetch(url, { method: methode, headers: { "Content-Type": genre }, body: corps && JSON.stringify(corps), signal: AbortSignal.timeout(10_000) });
    const texte = await r.text();                                  // Toujours lire la réponse : sinon, la connexion reste occupée.
    if (r.status === 404 && methode !== "PATCH") return null;
    if (!r.ok) throw new Refus(`HTTP ${r.status}`);
    return JSON.parse(texte);
  }

  lire(sorte, nom) {
    return this.appeler("GET", sorte, { nom });
  }

  async lesNotres(sorte, application) {
    const question = "?labelSelector=" + encodeURIComponent(`${ETIQUETTE}=${application}`);
    const objets = (await this.appeler("GET", sorte, { question }))?.items ?? [];
    return objets.sort((a, b) => parOctets(a.metadata.name, b.metadata.name));
  }

  // « Server-side apply » : le serveur retient quels champs sont à nous, et retire ceux que nous ne demandons plus.
  appliquer(objet) {
    return this.appeler("PATCH", objet.kind, { nom: objet.metadata.name, question: "?fieldManager=cursus&force=true", corps: objet, genre: "application/apply-patch+yaml" });
  }

  // Seulement CET objet : s'il a été recréé entre-temps sous le même nom, son uid a changé.
  supprimer(sorte, { metadata: { name, uid } }) {
    return this.appeler("DELETE", sorte, { nom: name, corps: { kind: "DeleteOptions", apiVersion: "v1", propagationPolicy: "Background", preconditions: { uid } } });
  }
}

function lireObjet(octets, espace, application) {
  let o;
  try {
    o = JSON.parse(octets.toString("utf8"));
  } catch {
    return null;
  }
  const meta = o?.metadata;
  if (!estObjet(o) || !estObjet(meta) || typeof o.kind !== "string" || SORTES.get(o.kind)?.[0] !== o.apiVersion) return null;
  if (typeof meta.name !== "string" || !NOM.test(meta.name) || (meta.namespace ?? espace) !== espace) return null;
  if (meta.labels === undefined) meta.labels = {};
  if (meta.annotations === undefined) meta.annotations = {};
  if (!estObjet(meta.labels) || !estObjet(meta.annotations)) return null;
  meta.labels[ETIQUETTE] = application;
  meta.annotations[EMPREINTE] = createHash("sha256").update(octets).digest("hex");
  return o;
}

// Tout est lu et vérifié avant le premier geste. Un seul fichier faux, et rien ne bouge.
function lireDossier(dossier, espace, application) {
  const voulus = new Map();
  for (const fichier of readdirSync(dossier).filter((f) => f.endsWith(".json") && !f.startsWith(".")).sort(parOctets)) {
    const o = lireObjet(readFileSync(join(dossier, fichier)), espace, application);
    if (!o) throw new Invalide(`${fichier} : objet refusé`);
    const cle = `${o.kind}/${o.metadata.name}`;
    if (voulus.has(cle)) throw new Invalide(`${fichier} : ${cle} est décrit deux fois`);
    voulus.set(cle, o);
  }
  if (!voulus.size) throw new Invalide("dossier vide : je ne supprime pas tout"); // Une copie ratée ressemble à « on ne veut plus rien ».
  const rang = [...SORTES.keys()];
  return new Map([...voulus].sort(([, a], [, b]) => rang.indexOf(a.kind) - rang.indexOf(b.kind) || parOctets(a.metadata.name, b.metadata.name)));
}

// Tout ce que l'on demande est-il là ? Le serveur ajoute des dizaines de champs : ils ne nous regardent pas.
function couvre(voulu, reel) {
  if (Array.isArray(voulu)) return Array.isArray(reel) && voulu.length === reel.length && voulu.every((v, i) => couvre(v, reel[i]));
  if (estObjet(voulu)) return estObjet(reel) && Object.entries(voulu).every(([k, v]) => couvre(v, Object.hasOwn(reel, k) ? reel[k] : null));
  return voulu === reel;
}

function sante({ metadata, spec = {}, status: etat = {} }) {
  if (etat.conditions?.some((c) => c.type === "Progressing" && c.status === "False")) return "degrade";
  if ((etat.observedGeneration ?? 0) < (metadata.generation ?? 0)) return "en_cours"; // Cet état parle encore de la version d'avant.
  const { updatedReplicas: aJour = 0, availableReplicas: disponibles = 0, replicas: toutes = 0 } = etat, voulues = spec.replicas ?? 1;
  return aJour >= voulues && disponibles >= voulues && toutes <= aJour ? "sain" : "en_cours";
}

async function unTour(dossier, cluster, application, reparer, elaguer) {
  let voulus;
  try {
    voulus = lireDossier(dossier, cluster.espace, application);
  } catch (e) {
    return { etat: "invalide", sante: "inconnu", actions: [], raison: e.message };
  }
  const actions = [], santes = [];
  const noter = (geste, sorte, nom) => actions.push({ geste, objet: `${sorte}/${nom}` });
  // Un refus concerne un objet : on le note et on passe au suivant. Une panne de réseau arrête le tour.
  const tenter = async (sorte, nom, travail) => {
    try {
      await travail();
    } catch (e) {
      if (!(e instanceof Refus)) throw e;
      noter("echouer", sorte, nom);
    }
  };

  try {
    for (const voulu of voulus.values()) {
      const sorte = voulu.kind, nom = voulu.metadata.name;
      await tenter(sorte, nom, async () => {
        let reel = await cluster.lire(sorte, nom);
        if (reel?.metadata.deletionTimestamp) return santes.push("en_cours"); // Il part. On le recréera au prochain tour.
        if (reel && note(reel, "labels", ETIQUETTE) !== application) return noter("refuser", sorte, nom); // Quelqu'un d'autre l'a créé.
        let geste = "";
        if (!reel) geste = "creer";
        else if (note(reel, "annotations", EMPREINTE) !== note(voulu, "annotations", EMPREINTE)) geste = "mettre_a_jour"; // Le dossier a changé.
        else if (!couvre(voulu, reel)) geste = reparer ? "reparer" : "signaler"; // Le cluster a changé, pas le dossier.
        if (geste && geste !== "signaler") reel = await cluster.appliquer(voulu);
        if (geste) noter(geste, sorte, nom);
        if (sorte === "Deployment") santes.push(sante(reel));
      });
    }
    if (!actions.some((a) => ["refuser", "echouer"].includes(a.geste))) { // On ne retire rien tant que le neuf n'est pas en place.
      for (const sorte of [...SORTES.keys()].reverse()) {
        for (const objet of await cluster.lesNotres(sorte, application)) {
          const nom = objet.metadata.name;
          if (voulus.has(`${sorte}/${nom}`) || objet.metadata.deletionTimestamp) continue;
          if (note(objet, "annotations", GARDER) === "true") noter("garder", sorte, nom);
          else if (!elaguer) noter("signaler", sorte, nom);
          else await tenter(sorte, nom, async () => { await cluster.supprimer(sorte, objet); noter("supprimer", sorte, nom); });
        }
      }
    }
  } catch (e) {
    return { etat: e instanceof Refus ? "erreur" : "injoignable", sante: "inconnu", actions, raison: e instanceof Refus ? e.message : e.name };
  }
  const gestes = new Set(actions.map((a) => a.geste));
  const etat = gestes.has("refuser") || gestes.has("echouer") ? "erreur" : gestes.has("signaler") ? "ecart" : "synchro";
  return { etat, sante: ["degrade", "en_cours"].find((s) => santes.includes(s)) ?? "sain", actions };
}

const env = process.env, arret = new AbortController();
for (const s of ["SIGTERM", "SIGINT"]) process.on(s, () => arret.abort());
for (const nom of ["KUBE_URL", "ESPACE", "APPLICATION"]) if (!env[nom]) throw new Error(`${nom} est obligatoire`);
const cluster = new Cluster(env.KUBE_URL, env.ESPACE), periode = Number(env.PERIODE_S ?? 0);
for (let derniere = ""; ;) {
  const bilan = await unTour(process.argv[2], cluster, env.APPLICATION, env.REPARER !== "0", env.ELAGUER !== "0");
  const ligne = JSON.stringify(bilan);
  if (ligne !== derniere) console.log(derniere = ligne);           // Un opérateur bavard n'est plus lu.
  if (!periode) {
    process.exitCode = CODES[bilan.etat];
    break;
  }
  await attendre(periode * 1000, null, { signal: arret.signal }).catch(() => {});
  if (arret.signal.aborted) break;
}
