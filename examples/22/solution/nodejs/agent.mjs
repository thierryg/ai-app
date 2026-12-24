// Un petit agent instrumenté : chaque réponse connaît sa trace et son coût. La télémétrie aide, elle ne gêne jamais.
import { randomBytes } from "node:crypto";
import { readFileSync } from "node:fs";
import { createInterface } from "node:readline";

const E = process.env, AGENT = "exploitation";
const LLM = E.LLM_BASE_URL, MODELE = E.LLM_MODEL || "faux-llm-1", OUTILS = E.OUTILS_URL, FOURNISSEUR = E.LLM_PROVIDER || "local";
const COLLECTEUR = (E.OTEL_EXPORTER_OTLP_ENDPOINT ?? "").replace(/\/+$/, ""), SERVICE = E.OTEL_SERVICE_NAME || "agent";
const INSTANCE = randomBytes(8).toString("hex"); // Deux agents du même nom ne mélangent pas leurs compteurs.
const CONTENU = E.OTEL_INSTRUMENTATION_GENAI_CAPTURE_CONTENT === "SPAN_ONLY"; // Toute autre valeur : aucun contenu.
const PRIX = (E.PRIX || "0,0,0").split(",").map(Number); // Entrée, cache, sortie, par million de jetons.
const nombre = (nom, defaut) => Number(E[nom] || defaut);
const ECHANTILLON = nombre("ECHANTILLON", 1), LENT_S = nombre("LENT_S", 30), TOURS = nombre("TOURS", 12), FILE_MAX = nombre("FILE_MAX", 512);
const DUREES = Array.from({ length: 14 }, (_, n) => 0.01 * 2 ** n);
const INTERNE = 1, CLIENT = 3;
const maintenant = () => performance.now() / 1000;
// Date.now() arrondit à la milliseconde : un enfant semblait finir après son parent.
const horloge = () => BigInt(Math.round((performance.timeOrigin + performance.now()) * 1000)) * 1000n;

// ---- Les données, au format OTLP ----

const masquer = (texte) => texte.replace(/[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)+/g, "[courriel]")
  .replace(/(?<![0-9])(\+33 ?|0)[1-9]([ .-]?[0-9]{2}){4}(?![0-9])/g, "[telephone]");

const sansDonneesPersonnelles = (x) => typeof x === "string" ? masquer(x) : Array.isArray(x) ? x.map(sansDonneesPersonnelles)
  : x && typeof x === "object" ? Object.fromEntries(Object.entries(x).map(([k, v]) => [k, sansDonneesPersonnelles(v)])) : x;

/** JavaScript n'a qu'un type de nombre. « Decimal » dit au collecteur que 2 est ici une durée ou un prix, pas un compte. */
class Decimal { constructor(v) { this.v = v; } }

function valeur(x) {
  if (x instanceof Decimal) return { doubleValue: x.v };
  if (typeof x === "boolean") return { boolValue: x };
  if (typeof x === "number") return Number.isInteger(x) ? { intValue: String(x) } : { doubleValue: x };
  if (typeof x === "string") return { stringValue: x };
  if (Array.isArray(x)) return { arrayValue: { values: x.map(valeur) } };
  return x === null ? {} : { kvlistValue: { values: attributs(x) } };
}
const attributs = (paires) => Object.entries(paires).filter(([, v]) => v !== undefined).map(([key, v]) => ({ key, value: valeur(v) }));

class Span {
  constructor(nom, genre, trace, parent, a) {
    Object.assign(this, { nom, genre, trace, parent, a, id: randomBytes(8).toString("hex"), debut: horloge(), chrono: maintenant() });
  }
  finir(erreur) {
    this.duree = maintenant() - this.chrono; // L'horloge murale peut reculer, pas celle-ci.
    this.fin = this.debut + BigInt(Math.round(this.duree * 1e9));
    if (erreur) this.a["error.type"] = this.erreur = erreur;
    return this.duree;
  }
  get traceparent() { return `00-${this.trace}-${this.id}-01`; }
  otlp() {
    return { traceId: this.trace, spanId: this.id, ...(this.parent && { parentSpanId: this.parent }), name: this.nom, kind: this.genre,
      startTimeUnixNano: String(this.debut), endTimeUnixNano: String(this.fin), attributes: attributs(this.a), status: this.erreur ? { code: 2 } : {} };
  }
}

/** Accumule, puis envoie après chaque mission. Un collecteur absent coûte deux secondes au plus, jamais une mission. */
class Telemetrie {
  debut = horloge(); spans = []; journaux = []; perdus = 0; compteurs = new Map(); histogrammes = new Map();

  serie(table, nom, etiquettes, neuve) {
    const cle = JSON.stringify([nom, Object.entries(etiquettes).sort()]);
    if (!table.has(cle)) table.set(cle, { nom, etiquettes, ...neuve() });
    return table.get(cle);
  }
  compter(nom, unite, quantite, etiquettes, decimal = false) {
    this.serie(this.compteurs, nom, etiquettes, () => ({ unite, decimal, total: 0 })).total += quantite;
  }
  mesurer(nom, secondes, etiquettes) {
    const h = this.serie(this.histogrammes, nom, etiquettes, () => ({ cases: Array(DUREES.length + 1).fill(0), somme: 0 }));
    h.cases[DUREES.filter((borne) => secondes > borne).length]++; // Une borne appartient à la case de gauche.
    h.somme += secondes;
  }
  garder(spans, journal) {
    this.spans.push(...spans);
    this.journaux = [...this.journaux, journal].slice(-FILE_MAX);
    const trop = this.spans.length - FILE_MAX; // Mémoire bornée : on perd les plus anciens, et on le dit.
    if (trop > 0) { this.perdus += trop; this.spans.splice(0, trop); }
  }
  metriques() {
    const dates = { startTimeUnixNano: String(this.debut), timeUnixNano: String(horloge()) }, sorties = {};
    for (const c of this.compteurs.values())
      (sorties[c.nom] ??= { name: c.nom, unit: c.unite, sum: { aggregationTemporality: 2, isMonotonic: true, dataPoints: [] } }).sum.dataPoints
        .push({ ...dates, ...(c.decimal ? { asDouble: c.total } : { asInt: String(c.total) }), attributes: attributs(c.etiquettes) });
    for (const h of this.histogrammes.values())
      (sorties[h.nom] ??= { name: h.nom, unit: "s", histogram: { aggregationTemporality: 2, dataPoints: [] } }).histogram.dataPoints
        .push({ ...dates, count: String(h.cases.reduce((a, b) => a + b)), sum: h.somme, bucketCounts: h.cases.map(String), explicitBounds: DUREES,
          attributes: attributs(h.etiquettes) });
    return Object.values(sorties);
  }
  async envoyer() {
    if (!COLLECTEUR) return;
    const remettre = async (chemin, ressource, portee, nom, contenu) => {
      const corps = { [ressource]: [{ resource: { attributes: attributs({ "service.name": SERVICE, "service.instance.id": INSTANCE }) }, [portee]: [{ scope: { name: "cursus.agent" }, [nom]: contenu }] }] };
      await (await poster(`${COLLECTEUR}/v1/${chemin}`, corps, 2)).arrayBuffer();
    };
    try {
      if (this.spans.length) { await remettre("traces", "resourceSpans", "scopeSpans", "spans", this.spans.map((s) => s.otlp())); this.spans = []; }
      await remettre("metrics", "resourceMetrics", "scopeMetrics", "metrics", this.metriques());
      if (this.journaux.length) { await remettre("logs", "resourceLogs", "scopeLogs", "logRecords", this.journaux); this.journaux = []; }
    } catch { /* On garde ce qui reste, et on réessaie après la mission suivante. */ }
  }
}

// ---- L'agent, et ses trois sortes de spans ----

class Http extends Error { constructor(code) { super(code); this.code = code; } }

async function poster(adresse, corps, delai = 120, entetes = {}) {
  const r = await fetch(adresse, { method: corps ? "POST" : "GET", body: corps && JSON.stringify(corps), signal: AbortSignal.timeout(delai * 1000),
    headers: { "Content-Type": "application/json", ...entetes } });
  if (!r.ok) { await r.arrayBuffer(); throw new Http(String(r.status)); }
  return r;
}

/** Peu de valeurs possibles : « error.type » devient une étiquette de métrique. */
const sorte = (e) => e instanceof Http ? e.code : e.name === "TimeoutError" ? "timeout"
  : e instanceof TypeError && (e.cause || e.message === "terminated") ? "connexion" : "reponse";

const CONTEXTE = /^00-(?!0{32})([0-9a-f]{32})-(?!0{16})([0-9a-f]{16})-[0-9a-f]{2}$/;

class Mission {
  tours = 0; entree = 0; sortie = 0; cout = 0; spans = [];

  constructor(demande, regles, telemetrie) {
    const recu = CONTEXTE.exec(demande.traceparent ?? "");
    Object.assign(this, { t: telemetrie, regles, tache: demande.tache, conversation: demande.conversation });
    this.racine = this.ouvrir(`invoke_agent ${AGENT}`, INTERNE, { "gen_ai.operation.name": "invoke_agent", "gen_ai.request.model": MODELE },
      recu?.[1] ?? randomBytes(16).toString("hex"), recu?.[2] ?? "");
  }
  ouvrir(nom, genre, a, trace = this.racine.trace, parent = this.racine.id) {
    const span = new Span(nom, genre, trace, parent, { "gen_ai.agent.name": AGENT, "gen_ai.conversation.id": this.conversation, ...a });
    this.spans.push(span);
    return span;
  }

  async discuter(messages, tools) {
    const adresse = new URL(LLM);
    const commun = { "gen_ai.operation.name": "chat", "gen_ai.provider.name": FOURNISSEUR, "gen_ai.request.model": MODELE };
    const span = this.ouvrir(`chat ${MODELE}`, CLIENT, { ...commun, "gen_ai.request.stream": true, "server.address": adresse.hostname,
      "server.port": Number(adresse.port) || (adresse.protocol === "https:" ? 443 : 80) });
    this.tours++;
    let erreur, usage, fin, vu = false, contenu = "";
    const appels = [];
    const lire = (morceau) => {
      if (!vu) {
        const premier = maintenant() - span.chrono;
        span.a["gen_ai.response.time_to_first_chunk"] = new Decimal(premier);
        this.t.mesurer("gen_ai.client.inference.time_to_first_chunk", premier, commun);
        vu = true;
      }
      Object.assign(span.a, { "gen_ai.response.id": morceau.id, "gen_ai.response.model": morceau.model });
      usage = morceau.usage ?? usage;
      for (const { delta = {}, finish_reason } of morceau.choices ?? []) {
        fin = finish_reason ?? fin;
        contenu += delta.content ?? "";
        for (const bout of delta.tool_calls ?? []) {
          const appel = appels[bout.index] ??= { id: "", type: "function", function: { name: "", arguments: "" } };
          appel.id += bout.id ?? "";
          for (const champ of ["name", "arguments"]) appel.function[champ] += bout.function?.[champ] ?? "";
        }
      }
    };
    try {
      const r = await poster(`${LLM}/chat/completions`, { model: MODELE, messages, tools, temperature: 0, max_tokens: 700, stream: true, stream_options: { include_usage: true } },
        120, { traceparent: span.traceparent, ...(E.LLM_API_KEY && { Authorization: `Bearer ${E.LLM_API_KEY}` }) });
      let reste = "";
      for await (const texte of r.body.pipeThrough(new TextDecoderStream())) {
        const lignes = (reste + texte).split("\n");
        reste = lignes.pop();
        for (const ligne of lignes) if (ligne.startsWith("data:") && ligne.slice(5).trim() !== "[DONE]") lire(JSON.parse(ligne.slice(5)));
      }
      if (fin !== "stop" && fin !== "tool_calls") throw new Error(`réponse incomplète : ${fin}`);
      return { role: "assistant", content: contenu, ...(appels.length && { tool_calls: appels }) };
    } catch (e) {
      erreur = sorte(e);
      throw e;
    } finally { // Même en panne, les jetons déjà payés sont comptés.
      if (usage) {
        const entree = usage.prompt_tokens ?? 0, sortie = usage.completion_tokens ?? 0, cache = usage.prompt_tokens_details?.cached_tokens ?? 0;
        const cout = ((entree - cache) * PRIX[0] + cache * PRIX[1] + sortie * PRIX[2]) / 1e6;
        this.entree += entree; this.sortie += sortie; this.cout += cout;
        Object.assign(span.a, { "gen_ai.usage.input_tokens": entree, "gen_ai.usage.output_tokens": sortie, "cursus.cout": new Decimal(cout),
          "gen_ai.usage.cache_read.input_tokens": cache || undefined });
        for (const [nom, quantite] of [["input_tokens", entree], ["cache_read.input_tokens", cache], ["output_tokens", sortie]])
          this.t.compter(`gen_ai.client.inference.usage.${nom}`, "{token}", quantite, commun);
        this.t.compter("cursus.cout", "EUR", cout, { "gen_ai.agent.name": AGENT, "gen_ai.request.model": MODELE }, true);
      }
      if (fin) span.a["gen_ai.response.finish_reasons"] = [fin];
      this.t.mesurer("gen_ai.client.inference.duration", span.finir(erreur), { ...commun, ...(erreur && { "error.type": erreur }) });
    }
  }

  async agir(appel, connus) {
    const nom = connus.has(appel.function.name) ? appel.function.name : "inconnu"; // Un nom inventé par le modèle ne crée pas une nouvelle série.
    const span = this.ouvrir(`execute_tool ${nom}`, INTERNE, { "gen_ai.operation.name": "execute_tool", "gen_ai.tool.name": nom, "gen_ai.tool.type": "function",
      "gen_ai.tool.call.id": appel.id });
    let erreur, resultat, args;
    try {
      try { args = JSON.parse(appel.function.arguments); } catch { erreur = "arguments"; resultat = { erreur: "les arguments ne sont pas du JSON" }; }
      if (!erreur) {
        if (CONTENU) span.a["gen_ai.tool.call.arguments"] = sansDonneesPersonnelles(args);
        resultat = nom === "inconnu" ? { erreur: "outil inconnu" }
          : await (await poster(`${OUTILS}/outils/${nom}`, args, 120, { traceparent: span.traceparent })).json();
        if ("erreur" in resultat) erreur = "outil";
      }
      return [JSON.stringify(resultat), erreur];
    } catch (e) {
      erreur = sorte(e);
      throw e;
    } finally {
      if (CONTENU && resultat) span.a["gen_ai.tool.call.result"] = sansDonneesPersonnelles(resultat);
      this.t.mesurer("gen_ai.execute_tool.duration", span.finir(erreur), { "gen_ai.tool.name": nom, ...(erreur && { "error.type": erreur }) });
    }
  }

  async conduire() {
    const contrats = (await (await poster(`${OUTILS}/outils`, undefined, 120, { traceparent: this.racine.traceparent })).json()).map(({ effet, ...c }) => c);
    const connus = new Set(contrats.map((c) => c.function.name));
    const messages = [{ role: "system", content: this.regles.consigne }, { role: "user", content: this.tache }];
    let erreurs = 0, muets = 0;
    while (this.tours < TOURS) {
      const message = await this.discuter(messages, [...contrats, this.regles.terminer]);
      messages.push(message);
      if (!message.tool_calls) {
        if (++muets === 3) return ["echec", "le modèle ne termine pas la mission"];
        messages.push({ role: "user", content: "Continue avec un outil, ou appelle « terminer »." });
        continue;
      }
      for (const appel of message.tool_calls) {
        if (appel.function.name === "terminer") {
          const fin = JSON.parse(appel.function.arguments);
          return [fin.issue, fin.compte_rendu];
        }
        const [contenu, erreur] = await this.agir(appel, connus);
        erreurs = erreur ? erreurs + 1 : 0;
        if (erreurs === 3) return ["echec", "3 erreurs d'outil de suite"];
        messages.push({ role: "tool", tool_call_id: appel.id, content: contenu });
      }
    }
    return ["budget", `${this.tours} tours`];
  }

  async traiter() {
    const [etat, reponse] = await this.conduire().catch((e) => ["erreur", sorte(e)]);
    this.clore(etat, reponse);
    return { etat, reponse, tours: this.tours, jetons: this.entree + this.sortie, cout: Number(this.cout.toFixed(6)), trace: this.racine.trace };
  }

  clore(etat, reponse) {
    const rate = ["echec", "budget", "erreur"].includes(etat), { racine } = this, duree = racine.finir(rate ? etat : undefined);
    const suite = { "cursus.issue": etat, "cursus.tours": this.tours, "cursus.cout": new Decimal(this.cout) };
    Object.assign(racine.a, { "gen_ai.usage.input_tokens": this.entree, "gen_ai.usage.output_tokens": this.sortie, ...suite });
    if (CONTENU) {
      const texte = (role, contenu, plus) => [{ role, parts: [{ type: "text", content: masquer(contenu) }], ...plus }];
      Object.assign(racine.a, { "gen_ai.input.messages": texte("user", this.tache), "gen_ai.output.messages": texte("assistant", reponse, { finish_reason: "stop" }) });
    }
    this.t.mesurer("gen_ai.invoke_agent.duration", duree, { "gen_ai.operation.name": "invoke_agent", "gen_ai.agent.name": AGENT, ...(rate && { "error.type": etat }) });
    // Le tri se fait à la fin, quand on sait : les échecs et les lenteurs restent toujours, le reste au tirage.
    const gardee = rate || duree >= LENT_S || parseInt(racine.trace.slice(-8), 16) / 2 ** 32 < ECHANTILLON;
    this.t.garder(gardee ? this.spans : [], { timeUnixNano: String(racine.fin), severityNumber: rate ? 13 : 9, severityText: rate ? "WARN" : "INFO", traceId: racine.trace,
      spanId: racine.id, body: { stringValue: "mission terminée" }, attributes: attributs({ ...suite, "cursus.trace_gardee": gardee }) });
  }
}

const telemetrie = new Telemetrie(), regles = JSON.parse(readFileSync(process.argv[2], "utf8"));
for await (const ligne of createInterface({ input: process.stdin })) {
  console.log(JSON.stringify(await new Mission(JSON.parse(ligne), regles, telemetrie).traiter()));
  await telemetrie.envoyer(); // Après la réponse : la personne n'attend pas nos mesures.
}
if (telemetrie.perdus) console.error(JSON.stringify({ spans_perdus: telemetrie.perdus }));
