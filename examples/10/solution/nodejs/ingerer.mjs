// Ingestion documentaire rejouable. La sortie est une fonction de l'entrée : mêmes octets, même résultat.
import { createHash } from "node:crypto";
import fs from "node:fs";
import path from "node:path";
import readline from "node:readline";

const CHAINE = "1"; // À changer dès qu'une règle change.
const MOTS_MAX = Number(process.env.MOTS_MAX ?? 120);
const MOTS_MIN = 20, SEUIL = 0.8;
const SECRETS = [/(mot de passe|password|api[_ -]?key|jeton|token)\s*[:=]\s*\S{8,}/i, /-----BEGIN [A-Z ]*PRIVATE KEY-----/];

class Refus extends Error {
  constructor(motif, detail) { super(motif); Object.assign(this, { motif, detail }); }
}

const empreinte = (octets) => createHash("sha256").update(octets).digest("hex");
const mots = (texte) => texte.split(/\s+/).filter(Boolean);
// L'ordre des octets, comme en Python : « localeCompare » dépend de la langue de la machine.
const comparer = (a, b) => Buffer.compare(Buffer.from(a), Buffer.from(b));

// --- Des octets au texte propre ---

const decodeurUtf8 = new TextDecoder("utf-8", { fatal: true }); // Retire aussi la marque d'ordre.
const decodeur1252 = new TextDecoder("windows-1252");
// Node.js décode le Windows-1252, mais ne l'encode pas : on construit la table inverse.
const INDEFINIS = /[\x81\x8d\x8f\x90\x9d]/g;
const VERS_1252 = new Map(Array.from({ length: 256 }, (_, i) => [decodeur1252.decode(Uint8Array.of(i)), i])
  .filter(([c]) => !c.match(INDEFINIS)));

function decoder(octets) {
  let texte;
  try {
    texte = decodeurUtf8.decode(octets);
  } catch {
    return [decodeur1252.decode(octets).replace(INDEFINIS, "\ufffd"), ["windows-1252"]];
  }
  const codes = Array.from(texte, (c) => VERS_1252.get(c));
  if (!codes.includes(undefined)) {
    try {
      const repare = decodeurUtf8.decode(Uint8Array.from(codes));
      if (repare !== texte) return [repare, ["double-encodage"]];
    } catch { /* Le texte était correct. */ }
  }
  return [texte, []];
}

// Node.js n'a pas de décodeur d'entités HTML. Cette table suffit au français ; une page quelconque demande une bibliothèque.
const ENTITES = Object.fromEntries(("amp & lt < gt > quot \" apos ' laquo « raquo » hellip … rsquo ’ euro € deg ° "
  + "agrave à acirc â ccedil ç eacute é egrave è ecirc ê euml ë icirc î iuml ï ocirc ô ugrave ù ucirc û uuml ü oelig œ "
  + "Agrave À Acirc Â Ccedil Ç Eacute É Egrave È Ecirc Ê Icirc Î Ocirc Ô Ucirc Û OElig Œ nbsp \u00a0").split(" ")
  .reduce((paires, mot, i, tous) => (i % 2 ? paires : [...paires, [mot, tous[i + 1]]]), []));

const entites = (texte) => texte.replace(/&(#x?[0-9a-f]+|\w+);/gi, (tout, nom) => {
  if (nom[0] !== "#") return ENTITES[nom] ?? tout;
  const code = /^#x/i.test(nom) ? parseInt(nom.slice(2), 16) : Number(nom.slice(1));
  return code > 0 && code <= 0x10ffff ? String.fromCodePoint(code) : "\ufffd";
});

function extraireHtml(source) {
  const metas = Object.fromEntries([...source.matchAll(/<meta name="(date|equipe)" content="([^"]*)"/g)]
    .map((m) => [m[1], entites(m[2])]));
  const texte = source.replace(/<!--.*?-->/gs, "")
    .replace(/<(script|style|nav|header|footer|aside|form|noscript|template|head)\b.*?<\/\1\s*>/gis, "")
    .replace(/\s+/g, " ")
    .replace(/<h([1-6])\b[^>]*>(.*?)<\/h\1>/gi, (_, n, t) => `\n\n${"#".repeat(n)} ${t}\n\n`)
    .replace(/<li\b[^>]*>/gi, "\n- ")
    .replace(/<tr\b[^>]*>/gi, "\n|").replace(/<t[dh]\b[^>]*>/gi, " ").replace(/<\/t[dh]>/gi, " |")
    .replace(/<\/?(p|div|ul|ol|table|br|section|main|article|pre)\b[^>]*>/gi, "\n\n")
    .replace(/<[^>]+>/g, "");
  return [entites(texte), metas];
}

function normaliser(texte) {
  return texte.normalize("NFC").replace(/\r\n?/g, "\n")
    .replace(/[\u200b\u200c\u200d\u2060\ufeff\u00ad]/g, "").replace(/[\u00a0\u202f\u2009]/g, " ")
    .replace(/[ \t]+$/gm, "").replace(/\n{3,}/g, "\n\n").replace(/^\n+|\n+$/g, "");
}

function entete(texte) {
  const lignes = texte.split("\n"), fin = lignes.indexOf("---", 1);
  if (lignes[0] !== "---" || fin < 0) return [texte, {}];
  const metas = {};
  for (const ligne of lignes.slice(1, fin)) {
    const m = ligne.match(/^(.*?):\s*(.*)$/);
    if (m) metas[m[1]] = m[2];
  }
  return [lignes.slice(fin + 1).join("\n").replace(/^\n+|\n+$/g, ""), metas];
}

function controler(texte) {
  const perdus = texte.split("\ufffd").length - 1;
  if (perdus) throw new Refus("illisible", `${perdus} caractères perdus`);
  if (mots(texte).length < MOTS_MIN) throw new Refus("trop_court", `${mots(texte).length} mots`);
  for (const motif of SECRETS) {
    const m = texte.match(motif);
    if (m) throw new Refus("secret", `ligne ${texte.slice(0, m.index).split("\n").length}`);
  }
}

function preparer(source, octets) {
  if (!octets.toString("latin1").trim()) throw new Refus("vide", "0 octet utile");
  const extension = path.extname(source).toLowerCase();
  if (![".md", ".txt", ".html"].includes(extension)) {
    throw new Refus("format", `${extension || "sans extension"} : extraction nécessaire`);
  }
  let [texte, corrections] = decoder(octets), metas = {}, autres;
  if (extension === ".html") {
    [texte, metas] = extraireHtml(texte);
    texte = texte.split("\n").map((l) => l.replace(/ {2,}/g, " ").trim()).join("\n");
  }
  [texte, autres] = entete(normaliser(texte));
  controler(texte);
  metas = { ...metas, ...autres };
  return { source, empreinte: empreinte(octets), chaine: CHAINE, corrections, titre: texte.match(/^# (.+)$/m)?.[1] ?? source,
    date: metas.date ?? "", equipe: metas.equipe ?? "", mots: mots(texte).length, texte };
}

// --- Doublons ---

function bardeaux(texte, taille = 5) {
  const liste = texte.toLowerCase().match(/[\p{L}\p{N}]+/gu) ?? [];
  return new Set(Array.from({ length: Math.max(1, liste.length - taille + 1) }, (_, i) => liste.slice(i, i + taille).join(" ")));
}

function separerDoublons(documents) {
  const ordre = [...documents].sort((a, b) => comparer(b.date, a.date) || a.source.length - b.source.length || comparer(a.source, b.source));
  const gardes = [], refuses = [];
  for (const document of ordre) {
    const ensemble = bardeaux(document.texte);
    let double = null;
    for (const [autre, reference] of gardes) {
      const communs = ensemble.intersection(reference).size;
      const ressemblance = communs / (ensemble.size + reference.size - communs);
      if (ressemblance >= SEUIL) {
        double = { source: document.source, empreinte: document.empreinte,
          motif: document.texte === autre.texte ? "doublon" : "quasi_doublon",
          detail: `${autre.source} à ${Math.floor(ressemblance * 100)} %` };
        break;
      }
    }
    if (double) refuses.push(double); else gardes.push([document, ensemble]);
  }
  return [gardes.map(([d]) => d), refuses];
}

// --- Découpage ---

function* blocs(lignes) {
  for (let i = 0; i < lignes.length;) {
    if (!lignes[i].trim()) { i++; continue; }
    const debut = i;
    if (/^#{1,6} /.test(lignes[i])) {
      yield ["titre", debut + 1, ++i];
    } else if (lignes[i].startsWith("```")) {
      do i++; while (i < lignes.length && !lignes[i].startsWith("```"));
      i = Math.min(i + 1, lignes.length);
      yield ["code", debut + 1, i];
    } else {
      while (i < lignes.length && lignes[i].trim() && !/^(#{1,6} |```)/.test(lignes[i])) i++;
      yield ["texte", debut + 1, i];
    }
  }
}

function decouper(document) {
  const lignes = document.texte.split("\n"), fragments = [], dejaVus = new Map();
  let chemin = [], courant = null;
  const fermer = () => {
    if (!courant) return;
    const { debut, fin, total } = courant;
    const titre = chemin.map(([, t]) => t).join(" > "), texte = lignes.slice(debut - 1, fin).join("\n");
    const cle = `${titre}\n${texte}`, rang = (dejaVus.get(cle) ?? 0) + 1;
    dejaVus.set(cle, rang);
    fragments.push({ id: empreinte([document.source, titre, rang, texte].join("\n")).slice(0, 16), source: document.source,
      empreinte: document.empreinte, chaine: CHAINE, titre, debut, fin, mots: total, date: document.date,
      equipe: document.equipe, texte });
    courant = null;
  };
  for (const [nature, debut, fin] of blocs(lignes)) {
    if (nature === "titre") {
      fermer();
      const [, dieses, titre] = lignes[debut - 1].match(/^(#+) (.*)$/);
      chemin = [...chemin.filter(([n]) => n < dieses.length), [dieses.length, titre.trim()]];
      continue;
    }
    const total = mots(lignes.slice(debut - 1, fin).join(" ")).length;
    if (courant && courant.total + total > MOTS_MAX) fermer();
    courant = courant ? { debut: courant.debut, fin, total: courant.total + total } : { debut, fin, total };
  }
  fermer();
  return fragments;
}

// --- Sorties ---

function ecrire(chemin, contenu) {
  fs.writeFileSync(`${chemin}.tmp`, contenu);
  fs.renameSync(`${chemin}.tmp`, chemin);
}

function ingerer(entrees, sortie) {
  const documents = [], quarantaine = [];
  for (const [source, octets] of entrees) {
    try {
      documents.push(preparer(source, octets));
    } catch (erreur) {
      if (!(erreur instanceof Refus)) throw erreur;
      quarantaine.push({ source, empreinte: empreinte(octets), motif: erreur.motif, detail: erreur.detail });
    }
  }
  const [gardes, refuses] = separerDoublons(documents);
  const parSource = (a, b) => comparer(a.source, b.source);
  gardes.sort(parSource);
  quarantaine.push(...refuses);
  quarantaine.sort(parSource);

  const textes = path.join(sortie, "textes"), fragments = [];
  fs.mkdirSync(textes, { recursive: true });
  const lignages = gardes.map(({ texte, ...document }) => {
    const nouveaux = decouper({ ...document, texte });
    fragments.push(...nouveaux);
    ecrire(path.join(textes, document.source), texte);
    return { ...document, fragments: nouveaux.length };
  });
  const attendus = new Set(gardes.map((d) => d.source));
  for (const nom of fs.readdirSync(textes)) if (!attendus.has(nom)) fs.unlinkSync(path.join(textes, nom));
  for (const [nom, elements] of Object.entries({ documents: lignages, quarantaine, fragments })) {
    ecrire(path.join(sortie, `${nom}.jsonl`), elements.map((e) => JSON.stringify(e) + "\n").join(""));
  }
  return { refus: new Set(quarantaine.map((q) => q.source)), documents: gardes.length, fragments: fragments.length };
}

// --- Au fil de l'eau ---

function valider(ligne) {
  const m = JSON.parse(ligne);
  const base64 = /^([A-Za-z0-9+/]{4})*([A-Za-z0-9+/]{2}==|[A-Za-z0-9+/]{3}=)?$/;
  if (typeof m.id !== "string" || !Number.isInteger(m.version) || typeof m.source !== "string"
    || !/^[A-Za-z0-9][A-Za-z0-9._-]*$/.test(m.source) || !["depot", "suppression"].includes(m.action)
    || (m.action === "depot" && !(typeof m.contenu === "string" && base64.test(m.contenu)))) throw new Error("message invalide");
  return m;
}

async function suivre(sortie) {
  fs.mkdirSync(sortie, { recursive: true });
  const chemin = path.join(sortie, "depot.json");
  const depot = new Map(fs.existsSync(chemin) ? Object.entries(JSON.parse(fs.readFileSync(chemin, "utf8"))) : []);
  const recalculer = () => ingerer([...depot].filter(([, d]) => d.action === "depot")
    .map(([source, d]) => [source, Buffer.from(d.contenu, "base64")]), sortie);
  recalculer(); // Répare une sortie laissée incomplète par un arrêt brutal.
  for await (const ligne of readline.createInterface({ input: process.stdin })) {
    let message;
    try {
      message = valider(ligne);
    } catch {
      console.log(JSON.stringify({ id: null, resultat: "invalide" }));
      continue;
    }
    const { id, source, version, action, contenu = "" } = message, connue = depot.get(source)?.version ?? -1;
    let resultat = version < connue ? "ancien" : "deja_vu";
    if (version > connue) {
      depot.set(source, { version, action, contenu });
      ecrire(chemin, JSON.stringify(Object.fromEntries([...depot].sort(([a], [b]) => comparer(a, b)))));
      const { refus } = recalculer();
      resultat = action === "suppression" ? "supprime" : refus.has(source) ? "quarantaine" : "ingere";
    }
    console.log(JSON.stringify({ id, resultat }));
  }
}

const [mode, sortie, ...dossiers] = process.argv.slice(2);
if (mode === "dossier" && dossiers.length) {
  const fichiers = dossiers.flatMap((d) => fs.readdirSync(d, { withFileTypes: true }).filter((f) => f.isFile())
    .map((f) => [f.name, fs.readFileSync(path.join(d, f.name))]));
  const { refus, documents, fragments } = ingerer(fichiers, sortie);
  console.log(JSON.stringify({ documents, fragments, quarantaine: refus.size }));
} else if (mode === "messages" && sortie && !dossiers.length) {
  await suivre(sortie);
} else {
  console.error("Usage : ingerer dossier <sortie> <entrée>... | ingerer messages <sortie>");
  process.exit(1);
}
