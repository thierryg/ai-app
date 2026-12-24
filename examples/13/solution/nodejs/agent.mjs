// Un agent borné, sans framework : une machine à états, un journal, et une fin que le programme vérifie.
import { readFileSync } from "node:fs";
import { createInterface } from "node:readline";

const { LLM_BASE_URL: LLM, LLM_MODEL, LLM_API_KEY, OUTILS_URL: OUTILS } = process.env;
const REGLES = JSON.parse(readFileSync(process.argv[2], "utf8"));   // Consignes et schémas, communs aux sept langages.
const REPETITIONS = 3, ERREURS = 3, REFUS = 2;

class Arret extends Error {
  constructor(etat, raison) {
    super(raison);
    this.etat = etat;
  }
}

async function http(adresse, corps) {
  const headers = { "Content-Type": "application/json" };
  if (adresse.startsWith(LLM) && LLM_API_KEY) headers.Authorization = `Bearer ${LLM_API_KEY}`;
  const reponse = await fetch(adresse, {
    method: corps === undefined ? "GET" : "POST", headers, body: JSON.stringify(corps), signal: AbortSignal.timeout(120_000),
  });
  if (!reponse.ok) throw new Error(`HTTP ${reponse.status}`);
  return reponse.json();
}

const lire = (texte) => {
  try { return JSON.parse(texte); } catch { return undefined; }
};

class Mission {
  tours = 0; jetons = 0; journal = []; plan = []; vus = new Map(); changements = 0; aVerifier = new Set(); debut = performance.now();

  constructor({ tache, mode = "react", budget = {} }) {
    Object.assign(this, { tache, mode, budget: { tours: 12, jetons: 40_000, secondes: 120, ...budget } });
  }

  noter(etat, details) { this.journal.push({ tour: this.tours, etat, ...details }); }

  // ---- Le modèle, et le budget contrôlé avant chaque appel ----

  async appeler(messages, options) {
    if (this.tours >= this.budget.tours) throw new Arret("budget", `${this.tours} tours`);
    if (this.jetons >= this.budget.jetons) throw new Arret("budget", `${this.jetons} jetons`);
    if (performance.now() - this.debut >= this.budget.secondes * 1000) throw new Arret("budget", "durée dépassée");
    this.tours++;
    const reponse = await http(`${LLM}/chat/completions`,
      { model: LLM_MODEL || "faux-llm-1", messages, temperature: 0, max_tokens: 700, ...options });
    this.jetons += reponse.usage?.total_tokens ?? 0;
    const { finish_reason: raison, message } = reponse.choices[0];
    if (raison !== "stop" && raison !== "tool_calls") throw new Arret("erreur", `réponse incomplète (${raison})`);
    return message;
  }

  async structurer(consigne, texte, schema) {
    const message = await this.appeler([{ role: "system", content: consigne }, { role: "user", content: texte }],
      { response_format: { type: "json_schema", json_schema: { name: "reponse", strict: true, schema } } });
    return JSON.parse(message.content);
  }

  // ---- Les états ----

  async planifier() {
    const outils = this.contrats.map(({ function: f }) => `- ${f.name} : ${f.description}`).join("\n");
    this.plan = (await this.structurer(REGLES.plan, `Outils :\n${outils}\n\nMission : ${this.tache}`, REGLES.schema_plan)).etapes;
    this.noter("planifier", { etapes: this.plan.length });
    const etapes = this.plan.map((e, i) => `${i + 1}. ${e}`).join("\n");
    this.messages[1].content += `\n\nPlan proposé, à adapter selon ce que tu constates :\n${etapes}`;
  }

  async agir({ function: { name: nom, arguments: texte } }) {
    const lus = lire(texte);
    let resultat = { erreur: "les arguments ne sont pas du JSON", conseil: "Envoyez un objet.", invalide: true };
    if (!this.contrats.some((c) => c.function.name === nom)) resultat = { erreur: "outil inconnu", conseil: "Utilisez un outil de la liste." };
    else if (lus !== undefined) resultat = await http(`${OUTILS}/outils/${nom}`, lus);
    const reussi = !("erreur" in resultat), service = String(lus?.service);
    this.noter("agir", { outil: nom, arguments: lus ?? {}, statut: reussi ? "ok" : "erreur" });
    const effet = this.effets.has(nom);
    if (effet && !resultat.invalide) this.aVerifier.add(service);   // Un appel refusé n'a rien touché.
    else if (nom === "lire_etat" && resultat.resultat?.etat === "en marche") this.aVerifier.delete(service);
    if (effet && reussi) this.changements++;
    // Une lecture refaite après une réparation n'est pas une répétition : le monde a changé.
    const contenu = JSON.stringify(resultat), cle = JSON.stringify([nom, texte, contenu, effet ? 0 : this.changements]);
    this.vus.set(cle, (this.vus.get(cle) ?? 0) + 1);
    if (this.vus.get(cle) === REPETITIONS) throw new Arret("boucle", `${nom} répété ${REPETITIONS} fois, avec le même résultat`);
    return [contenu, reussi];
  }

  // Le modèle dit avoir fini. Ce contrôle ne lui demande pas son avis : il relit le journal.
  verifier(fin) {
    if (!["resolu", "impossible", "information"].includes(fin?.issue) || !fin.compte_rendu) return "issue ou compte_rendu manquant";
    if (fin.issue === "resolu" && this.aVerifier.size) {
      return `rien ne prouve que ${[...this.aVerifier].sort().join(", ")} fonctionne : appelle lire_etat, puis répare ou termine avec « impossible »`;
    }
    return "";
  }

  async critiquer(fin) {
    const lignes = this.journal.map((l) => JSON.stringify(l)).join("\n");
    const avis = await this.structurer(REGLES.critique,
      `Demande : ${this.tache}\n\nJournal :\n${lignes}\n\nCompte rendu : ${JSON.stringify(fin)}`, REGLES.schema_critique);
    this.noter("critiquer", { statut: avis.accepte ? "accepte" : "refuse" });
    return avis.accepte ? "" : avis.manque || "travail refusé par la relecture";
  }

  // ---- La boucle ----

  async conduire() {
    const recus = await http(`${OUTILS}/outils`);
    this.effets = new Set(recus.filter((c) => c.effet).map((c) => c.function.name));
    this.contrats = recus.map(({ effet, ...contrat }) => contrat);
    this.messages = [{ role: "system", content: REGLES.consigne }, { role: "user", content: this.tache }];
    if (this.mode === "plan") await this.planifier();
    let refus = 0, critiques = 0, erreurs = 0;
    const refuser = (raison) => {
      this.noter("refuser", { raison });
      if (++refus > REFUS) throw new Arret("echec", `fin refusée : ${raison}`);
    };
    for (;;) {
      const message = await this.appeler(this.messages, { tools: [...this.contrats, REGLES.terminer] });
      this.messages.push(message);
      if (!message.tool_calls?.length) {                                  // Du texte sans outil : ce n'est pas une fin.
        refuser("aucun outil appelé");
        this.messages.push({ role: "user", content: "Continue avec un outil, ou appelle « terminer »." });
        continue;
      }
      for (const appel of message.tool_calls) {
        let contenu, reussi;
        if (appel.function.name !== "terminer") {
          [contenu, reussi] = await this.agir(appel);
          erreurs = reussi ? 0 : erreurs + 1;
          if (erreurs === ERREURS) throw new Arret("echec", `${ERREURS} erreurs d'outil de suite`);
        } else {
          const fin = lire(appel.function.arguments);
          let manque = this.verifier(fin);
          if (!manque && this.mode === "critique" && critiques++ === 0) manque = await this.critiquer(fin);
          if (!manque) {
            this.noter("terminer", { statut: fin.issue });
            return fin;
          }
          refuser(manque);
          contenu = JSON.stringify({ erreur: "mission non terminée", conseil: manque });
        }
        this.messages.push({ role: "tool", tool_call_id: appel.id, content: contenu });
      }
    }
  }
}

for await (const ligne of createInterface({ input: process.stdin })) {
  const mission = new Mission(JSON.parse(ligne));
  let etat, reponse;
  try {
    ({ issue: etat, compte_rendu: reponse } = await mission.conduire());
  } catch (erreur) {
    [etat, reponse] = erreur instanceof Arret ? [erreur.etat, erreur.message] : ["erreur", erreur.name];
  }
  const { tours, jetons, plan, journal } = mission;
  console.log(JSON.stringify({ etat, reponse, tours, jetons, plan, journal }));
}
