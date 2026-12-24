// Le workflow : la suite des décisions. Ce fichier s'exécute dans un bac à sable, sans réseau, où l'horloge est rejouée.
const { proxyActivities, defineSignal, defineQuery, setHandler, condition, workflowInfo, patched, ActivityFailure } = require("@temporalio/workflow");

const SEUIL = 1000;
const TOURS = 6;
const CATALOGUE = { chercher_trains: "trains", chercher_hotels: "hotels" };
const retry = { initialInterval: "200ms", maximumAttempts: 4 };
const { chercher, faire } = proxyActivities({ startToCloseTimeout: "5s", retry });
const { demanderModele } = proxyActivities({ startToCloseTimeout: "60s", retry });
// Une annulation ne renonce jamais : sinon, il reste une chambre que personne n'occupera.
const { annuler, faire: prevenir } = proxyActivities({ startToCloseTimeout: "5s", retry: { initialInterval: "200ms", maximumInterval: "5m" } });

class APreciser extends Error {}

async function Voyage(demande) {
  const id = workflowInfo().workflowId;
  let etape = "l'agent prépare", decision;
  setHandler(defineQuery("ou_en_est"), () => etape);
  setHandler(defineSignal("decider"), (d) => { decision ??= d; });   // La première réponse compte.

  let choix;
  try {
    choix = await preparer(demande.texte);
  } catch (erreur) {
    if (erreur instanceof APreciser) return { id, etat: "à préciser", motif: erreur.message, total: 0 };
    throw erreur;
  }
  const { total } = choix;
  if (total >= SEUIL) {
    etape = "attend l'accord";
    const recu = await condition(() => decision !== undefined, (demande.delai_accord_s ?? 3 * 24 * 3600) * 1000);
    if (!recu) return { id, etat: "expiré", motif: "personne n'a répondu", total };
    if (decision.accord !== true) return { id, etat: "refusé", motif: `refus de ${decision.par}`, total };
  }
  etape = "réserve";
  return { id, ...(await reserver(id, choix)), total };
}

/** La boucle de l'agent. Chaque appel au modèle et à un outil est une activité : aucun n'est payé deux fois. */
async function preparer(texte) {
  const messages = [{ role: "user", content: texte }], prix = new Map();
  for (let tour = 0; tour < TOURS; tour++) {
    const reponse = await demanderModele(messages);
    messages.push(reponse);
    if (!reponse.tool_calls?.length) return verifier(reponse.content ?? "", prix);
    for (const appel of reponse.tool_calls) {
      const quoi = CATALOGUE[appel.function.name];
      let ville;
      try { ({ ville } = JSON.parse(appel.function.arguments)); } catch { /* arguments illisibles : aucune offre */ }
      const offres = quoi && ville ? await chercher(quoi, ville) : [];
      for (const o of offres) prix.set(o.ref, o.prix);
      messages.push({ role: "tool", tool_call_id: appel.id, content: JSON.stringify(offres) });
    }
  }
  throw new APreciser("l'agent n'a pas conclu");
}

/** Le modèle propose. Les prix viennent du catalogue, jamais de sa réponse. */
function verifier(contenu, prix) {
  let choix;
  try { choix = JSON.parse(contenu.slice(contenu.indexOf("{"), contenu.lastIndexOf("}") + 1)); } catch { throw new APreciser("proposition illisible"); }
  const { train, hotel, nuits } = choix;
  if (!prix.has(train) || !prix.has(hotel) || !Number.isInteger(nuits) || nuits < 1 || nuits > 30) throw new APreciser("proposition illisible");
  return { train, hotel, nuits, total: prix.get(train) + nuits * prix.get(hotel) };
}

/** La saga : trois actions, et pour chacune son contraire, noté AVANT d'agir. */
async function reserver(id, { train, hotel, nuits, total }) {
  const aDefaire = [];
  try {
    for (const [action, corps] of [["trains", { ref: train }], ["hotels", { ref: hotel, nuits }], ["paiements", { montant: total }]]) {
      aDefaire.push(action);
      await faire(action, `${id}-${action}`, corps);
    }
  } catch (erreur) {
    if (!(erreur instanceof ActivityFailure)) throw erreur;
    for (const action of aDefaire.toReversed()) await annuler(action, `${id}-${action}`);
    return { etat: "annulé", motif: `${aDefaire.at(-1)} : ${erreur.cause?.message}` };
  }
  // Ajouté en version 2. Les voyages commencés avant n'ont pas cette étape.
  if (patched("prevenir")) await prevenir("messages", `${id}-messages`, { texte: "Voyage réservé" });
  return { etat: "réservé", motif: "" };
}

module.exports = { Voyage };
