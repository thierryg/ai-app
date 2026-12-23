// Client résilient : délai, reprise avec attente dispersée, disjoncteur et concurrence limitée.
import { setTimeout as pause } from "node:timers/promises";

const ATTENTE_MAXIMALE = 5000;

// Aucun verrou : une seule portion de JavaScript s'exécute à la fois, et ces méthodes ne contiennent pas d'await.
class Disjoncteur {
  #echecs = 0;
  #ouvertDepuis = null;
  #essaiEnCours = false;

  constructor(seuil, repos) {
    this.seuil = seuil;
    this.repos = repos;
  }

  autoriser() {
    if (this.#ouvertDepuis === null) return true;
    if (this.#essaiEnCours || performance.now() - this.#ouvertDepuis < this.repos) return false;
    return (this.#essaiEnCours = true);
  }

  signaler(succes) {
    if (succes) {
      this.#echecs = 0;
      this.#ouvertDepuis = null;
    } else {
      this.#echecs++;
      if (this.#essaiEnCours || (this.#ouvertDepuis === null && this.#echecs >= this.seuil)) {
        this.#ouvertDepuis = performance.now();
      }
    }
    this.#essaiEnCours = false;
  }
}

const reglage = (nom, defaut) => Number.parseInt(process.env[nom] || defaut, 10);
const passagere = (code) => code === 0 || code === 429 || code >= 500;

const { LLM_BASE_URL: base, LLM_MODEL: modele = "faux-llm-1", LLM_API_KEY: cle } = process.env;
const delai = reglage("DELAI_MS", 10000);
const essais = reglage("ESSAIS", 3);
const attente = reglage("ATTENTE_MS", 100);
const disjoncteur = new Disjoncteur(reglage("SEUIL", 5), reglage("REPOS_MS", 1000));
const bilan = { reussies: 0, echouees: 0, refusees: 0, tentatives: 0 };

/** Un seul essai. Le code 0 signifie que le serveur n'a pas répondu. */
async function appeler(question) {
  try {
    const reponse = await fetch(`${base}/chat/completions`, {
      method: "POST",
      headers: { "Content-Type": "application/json", ...(cle && { Authorization: `Bearer ${cle}` }) },
      body: JSON.stringify({ model: modele, messages: [{ role: "user", content: question }] }),
      signal: AbortSignal.timeout(delai),
    });
    await reponse.arrayBuffer();
    return { code: reponse.status, minimum: (Number.parseInt(reponse.headers.get("retry-after"), 10) || 0) * 1000 };
  } catch {
    return { code: 0, minimum: 0 };
  }
}

async function demander(question) {
  for (let essai = 1; ; essai++) {
    if (!disjoncteur.autoriser()) return "refusees";
    bilan.tentatives++;
    const { code, minimum } = await appeler(question);
    disjoncteur.signaler(!passagere(code));
    if (code === 200) return "reussies";
    if (!passagere(code) || essai >= essais) return "echouees";
    const plein = Math.min(attente * 2 ** (essai - 1), ATTENTE_MAXIMALE);
    await pause(Math.max(minimum, Math.ceil(plein * (0.5 + Math.random() / 2))));
  }
}

const [texte, ...reste] = process.argv.slice(2);
const nombre = /^\d+$/.test(texte ?? "") ? Number(texte) : 0;
if (!base || nombre < 1 || reste.length) {
  console.error("erreur : usage : LLM_BASE_URL=http://hôte/v1 client nombre");
  process.exitCode = 2;
} else {
  const debut = performance.now();
  const intervalle = reglage("INTERVALLE_MS", 0);
  let suivant = 0;
  // Chaque « ouvrier » est une fonction asynchrone : leur nombre fixe la concurrence, sans aucun thread.
  const ouvrier = async () => {
    while (suivant < nombre) {
      const rang = suivant++;
      const reste = debut + rang * intervalle - performance.now();
      if (reste > 0) await pause(Math.ceil(reste));
      bilan[await demander(`requête ${rang + 1}`)]++;
    }
  };
  await Promise.all(Array.from({ length: reglage("CONCURRENCE", 4) }, ouvrier));
  console.log(Object.entries(bilan).map(([nom, valeur]) => `${nom}=${valeur}`).join(" "));
  process.exitCode = bilan.reussies === nombre ? 0 : 1;
}
