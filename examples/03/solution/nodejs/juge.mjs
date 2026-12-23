// Juge de déploiement : promouvoir, attendre ou revenir, d'après des mesures lues sur l'entrée standard.
import { readFileSync } from "node:fs";

const CODES = { promouvoir: 0, revenir: 1, attendre: 3 };

function entier(objet, champ, minimum) {
  const valeur = objet[champ];
  if (!Number.isSafeInteger(valeur) || valeur < minimum) {
    throw new Error(`${champ} : entier supérieur ou égal à ${minimum} attendu`);
  }
  return valeur;
}

function lire(texte) {
  const { regles, en_place, candidate } = JSON.parse(texte);
  const mesure = (m) => {
    const lue = { requetes: entier(m, "requetes", 0), echecs: entier(m, "echecs", 0), p95: entier(m, "p95_ms", 0) };
    if (lue.echecs > lue.requetes) throw new Error("plus d'échecs que de requêtes");
    return lue;
  };
  return {
    minimum: entier(regles, "requetes_min", 1),
    erreursMax: entier(regles, "erreurs_max_pour_mille", 0),
    lenteurMax: entier(regles, "lenteur_max_pour_cent", 100),
    enPlace: mesure(en_place),
    candidate: mesure(candidate),
  };
}

function juger({ minimum, erreursMax, lenteurMax, enPlace, candidate }) {
  // Ces échecs suffisent déjà à dépasser la limite, même si toutes les requêtes suivantes réussissent.
  if (candidate.echecs * 1000 > erreursMax * Math.max(candidate.requetes, minimum)) return ["revenir", "erreurs"];
  if (candidate.requetes < minimum) return ["attendre", "echantillon"];
  if (enPlace.requetes < minimum) return ["attendre", "reference"];
  if (candidate.p95 * 100 > lenteurMax * enPlace.p95) return ["revenir", "lenteur"];
  return ["promouvoir", "sain"];
}

try {
  const [decision, raison] = juger(lire(readFileSync(0, "utf8")));
  console.log(JSON.stringify({ decision, raison }));
  process.exitCode = CODES[decision];
} catch (erreur) {
  console.error("mesures invalides :", erreur.message);
  process.exitCode = 2;
}
