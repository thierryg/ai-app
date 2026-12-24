// Les activités : tout ce qui touche au monde extérieur. Elles peuvent échouer, attendre, et être relancées.
const { ApplicationFailure } = require("@temporalio/activity");

const AGENCE = process.env.AGENCE ?? "http://127.0.0.1:8131";
const MODELE = process.env.MODELE_URL ?? `${AGENCE}/v1`;

const CONSIGNE = `Tu prépares un déplacement professionnel. Appelle chercher_trains, puis chercher_hotels, pour la ville demandée.
Réponds ensuite avec un seul objet JSON, sans autre texte : {"train": "référence", "hotel": "référence", "nuits": nombre}`;
const outil = (name, description) => ({ type: "function", function: { name, description,
  parameters: { type: "object", properties: { ville: { type: "string" } }, required: ["ville"] } } });
const OUTILS = [outil("chercher_trains", "Trains vers une ville"), outil("chercher_hotels", "Hôtels d'une ville")];

async function appeler(method, url, corps, cle) {
  const reponse = await fetch(url, {
    method, signal: AbortSignal.timeout(60_000),
    headers: { "Content-Type": "application/json", ...(cle && { "Idempotency-Key": cle }) },
    body: method === "GET" ? undefined : JSON.stringify(corps ?? {}),
  });
  if (!reponse.ok) {
    // 429 et 5xx passeront peut-être. Le reste donnera toujours la même réponse : inutile de réessayer.
    const nonRetryable = reponse.status < 500 && reponse.status !== 429;
    throw ApplicationFailure.create({ message: `code ${reponse.status}`, type: nonRetryable ? "Refus" : "Passager", nonRetryable });
  }
  return reponse.json();
}

module.exports = {
  async demanderModele(messages) {
    const corps = { model: process.env.MODELE ?? "factice", temperature: 0, tools: OUTILS,
      messages: [{ role: "system", content: CONSIGNE }, ...messages] };
    return (await appeler("POST", `${MODELE}/chat/completions`, corps)).choices[0].message;
  },
  chercher: (quoi, ville) => appeler("GET", `${AGENCE}/catalogue/${quoi}/${encodeURIComponent(ville)}`),
  faire: (action, cle, corps) => appeler("POST", `${AGENCE}/${action}`, corps, cle),
  annuler: (action, cle) => appeler("DELETE", `${AGENCE}/${action}/${cle}`),
};
