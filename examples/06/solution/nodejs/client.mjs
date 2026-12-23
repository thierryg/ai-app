// Client de discussion portable : flux, reprise prudente, sortie validée, deux formats d'API.
import { readFileSync } from "node:fs";
import { setTimeout as dormir } from "node:timers/promises";

const CONSIGNE = "Extrais l'incident décrit par le message. Champs : service, gravite (basse, moyenne ou haute), " +
  "hote et port. Mets null si le message ne donne pas l'information.";
const env = process.env;

/** « definitif » interdit de réessayer. « minimum » : attente demandée par le serveur, en millisecondes. */
class Echec extends Error {
  constructor(message, { definitif = false, minimum = 0 } = {}) {
    super(message);
    Object.assign(this, { definitif, minimum });
  }
}

const FORMATS = {
  openai: {
    chemin: "/chat/completions",
    fins: { stop: "complet", length: "longueur", content_filter: "refus" },
    entetes: (cle) => (cle ? { authorization: `Bearer ${cle}` } : {}),
    corps(model, maximum, question, schema) {
      const messages = [{ role: "user", content: question }];
      const corps = {
        model, messages, max_completion_tokens: maximum, stream: true, stream_options: { include_usage: true },
      };
      if (schema) {
        messages.unshift({ role: "system", content: CONSIGNE });
        corps.response_format = { type: "json_schema", json_schema: { name: "sortie", strict: true, schema } };
      }
      if (env.LLM_REASONING_EFFORT) corps.reasoning_effort = env.LLM_REASONING_EFFORT;
      return corps;
    },
    /** Met la réponse à jour et renvoie le nouveau morceau de texte. */
    lire(donnees, reponse) {
      if (donnees === "[DONE]") {
        reponse.terminee = true;
        return "";
      }
      const bloc = JSON.parse(donnees);
      if (bloc.error) throw new Echec("erreur signalée dans le flux");
      if (bloc.usage) {
        reponse.entree = bloc.usage.prompt_tokens;
        reponse.sortie = bloc.usage.completion_tokens;
      }
      const choix = bloc.choices?.[0]; // Absent du bloc de consommation.
      if (choix?.finish_reason && reponse.fin !== "refus") {
        reponse.fin = this.fins[choix.finish_reason] ?? "inconnue";
      }
      if (choix?.delta?.refusal) reponse.fin = "refus";
      return choix?.delta?.content ?? "";
    },
  },
  anthropic: {
    chemin: "/messages",
    fins: { end_turn: "complet", stop_sequence: "complet", max_tokens: "longueur", refusal: "refus" },
    entetes: (cle) => ({ "anthropic-version": "2026-10-21", ...(cle && { "x-api-key": cle }) }),
    corps(model, maximum, question, schema) {
      const corps = { model, max_tokens: maximum, stream: true, messages: [{ role: "user", content: question }] };
      if (schema) {
        corps.system = CONSIGNE;
        corps.output_config = { format: { type: "json_schema", schema } };
      }
      return corps;
    },
    lire(donnees, reponse) {
      const bloc = JSON.parse(donnees);
      switch (bloc.type) {
        case "error":
          throw new Echec("erreur signalée dans le flux");
        case "message_start": { // Les jetons relus dans le cache sont comptés à part.
          const u = bloc.message.usage;
          reponse.entree = u.input_tokens + (u.cache_read_input_tokens ?? 0) + (u.cache_creation_input_tokens ?? 0);
          return "";
        }
        case "content_block_delta":
          return bloc.delta.text ?? "";
        case "message_delta":
          reponse.fin = this.fins[bloc.delta.stop_reason] ?? "inconnue";
          reponse.sortie = bloc.usage.output_tokens;
          return "";
        case "message_stop":
          reponse.terminee = true;
          return "";
        default: // « ping » et les types inconnus sont ignorés.
          return "";
      }
    },
  },
};

/** Assemble les événements SSE. Le décodeur garde les octets d'un caractère coupé entre deux paquets. */
async function* evenements(flux) {
  const decodeur = new TextDecoder("utf-8");
  let reste = "";
  let donnees = [];
  for await (const paquet of flux) {
    const lignes = (reste + decodeur.decode(paquet, { stream: true })).split("\n");
    reste = lignes.pop(); // La dernière ligne n'est peut-être pas finie.
    for (const brute of lignes) {
      const ligne = brute.replace(/\r$/, "");
      if (ligne.startsWith("data:")) {
        donnees.push(ligne.slice(5).replace(/^ /, ""));
      } else if (ligne === "" && donnees.length) {
        yield donnees.join("\n");
        donnees = [];
      }
    }
  }
}

/** Un seul essai. Remplit « reponse » au fil du flux. */
async function essayer(format, corps, afficher, reponse) {
  const coupe = new AbortController();
  const minuteur = setTimeout(() => coupe.abort(new Error("délai dépassé")), Number(env.DELAI_S || 120) * 1000);
  try {
    const recue = await fetch(env.LLM_BASE_URL + format.chemin, {
      method: "POST",
      headers: { "content-type": "application/json", ...format.entetes(env.LLM_API_KEY) },
      body: JSON.stringify(corps),
      signal: coupe.signal,
    });
    if (recue.status !== 200) {
      const attente = recue.headers.get("retry-after") ?? "";
      throw new Echec(`HTTP ${recue.status}`, {
        minimum: /^\d{1,6}$/.test(attente) ? Number(attente) * 1000 : 0,
        definitif: recue.headers.get("x-should-retry") === "false" || (recue.status !== 429 && recue.status < 500),
      });
    }
    for await (const donnees of evenements(recue.body)) {
      const morceau = format.lire(donnees, reponse);
      reponse.texte += morceau;
      if (afficher && morceau) process.stdout.write(morceau);
      if (reponse.terminee) return;
    }
    throw new Echec("flux interrompu");
  } catch (erreur) {
    throw erreur instanceof Echec ? erreur : new Echec(`flux illisible ou coupé (${erreur.name})`);
  } finally {
    clearTimeout(minuteur);
    coupe.abort(); // Ferme la connexion : le serveur cesse de générer.
  }
}

/** Transforme le texte en incident, ou lève une erreur. Le schéma du serveur ne suffit pas. */
function valider(texte) {
  const objet = JSON.parse(texte);
  const attendus = ["gravite", "hote", "port", "service"];
  if (objet === null || typeof objet !== "object" || Object.keys(objet).sort().join() !== attendus.join()) {
    throw new Error("les quatre champs attendus, et eux seuls, doivent être présents");
  }
  const { service, gravite, hote, port } = objet;
  if (typeof service !== "string" || !service.trim()) throw new Error("service : texte non vide attendu");
  if (!["basse", "moyenne", "haute"].includes(gravite)) throw new Error("gravite : valeur inconnue");
  if (hote !== null && typeof hote !== "string") throw new Error("hote : texte ou null attendu");
  if (port !== null && !(Number.isInteger(port) && port >= 1 && port <= 65535)) {
    throw new Error("port : entier de 1 à 65535 ou null attendu");
  }
  return { service, gravite, hote, port };
}

async function principal([commande, chemin, ...trop]) {
  const format = Object.hasOwn(FORMATS, env.LLM_API || "openai") && FORMATS[env.LLM_API || "openai"];
  const extraire = commande === "extraire" && chemin !== undefined && !trop.length;
  if (!(extraire || (commande === "discuter" && chemin === undefined)) || !format || !env.LLM_BASE_URL) {
    console.error("erreur : usage : LLM_BASE_URL=… client discuter | extraire schema.json");
    return 2;
  }
  const schema = extraire ? JSON.parse(readFileSync(chemin, "utf8")) : null;
  const question = readFileSync(0, "utf8").trim();
  const corps = format.corps(env.LLM_MODEL || "faux-llm-1", Number(env.LLM_MAX_JETONS || 4096), question, schema);
  const essais = Number(env.ESSAIS || 3);
  let reponse;
  for (let essai = 1; ; essai++) {
    reponse = { texte: "", fin: "inconnue", entree: 0, sortie: 0, terminee: false };
    try {
      await essayer(format, corps, !extraire, reponse);
      break;
    } catch (erreur) {
      if (reponse.texte && !extraire) { // Un texte déjà lu par quelqu'un ne se rejoue pas.
        console.error(`\nerreur : réponse interrompue, ${erreur.message}`);
        return 3;
      }
      if (erreur.definitif || essai >= essais) {
        console.error(`erreur : ${erreur.message}`);
        return 1;
      }
      const dispersee = Number(env.ATTENTE_MS || 500) * 2 ** (essai - 1) * (0.5 + Math.random() / 2);
      await dormir(Math.max(erreur.minimum, dispersee));
    }
  }
  console.error(`fin=${reponse.fin} entree=${reponse.entree} sortie=${reponse.sortie}`);
  if (!extraire) {
    console.log();
    return reponse.fin === "refus" ? 4 : 0;
  }
  if (reponse.fin !== "complet") {
    console.error("erreur : réponse incomplète ou refusée");
    return 4;
  }
  try {
    console.log(JSON.stringify(valider(reponse.texte)));
  } catch (erreur) {
    console.error(`erreur : sortie invalide, ${erreur.message}`);
    return 4;
  }
  return 0;
}

process.exitCode = await principal(process.argv.slice(2));
