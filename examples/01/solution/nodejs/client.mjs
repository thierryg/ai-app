// Pose une question à un modèle par l'API « Chat Completions » et affiche la réponse.
const CODES = { usage: 2, reseau: 3, http: 4, reponse: 5 };

class Echec extends Error {
  constructor(famille, message) {
    super(message);
    this.code = CODES[famille];
  }
}

async function demander({ base, modele, cle, question, delai = 30_000 }) {
  const effort = process.env.LLM_REASONING_EFFORT;
  let reponse, contenu;
  try {
    reponse = await fetch(`${base}/chat/completions`, {
      method: "POST",
      headers: { "Content-Type": "application/json", ...(cle && { Authorization: `Bearer ${cle}` }) },
      body: JSON.stringify({
        model: modele,
        messages: [{ role: "user", content: question }],
        ...(effort && { reasoning_effort: effort }),
      }),
      signal: AbortSignal.timeout(delai),
    });
    contenu = await reponse.text();
  } catch (erreur) {
    // fetch place la vraie cause (ECONNREFUSED…) dans « cause ».
    throw new Echec("reseau", `serveur injoignable : ${erreur.cause?.code ?? erreur.message}`);
  }
  // fetch ne lève aucune exception sur un code 4xx ou 5xx : il faut tester « ok ».
  if (!reponse.ok) throw new Echec("http", `le serveur a répondu HTTP ${reponse.status}`);
  try {
    const { choices, usage } = JSON.parse(contenu);
    const texte = choices[0].message.content;
    if (typeof texte !== "string") throw new TypeError("contenu absent");
    return { texte, entree: usage.prompt_tokens, sortie: usage.completion_tokens };
  } catch {
    throw new Echec("reponse", "réponse inattendue du serveur");
  }
}

try {
  const { LLM_BASE_URL: base, LLM_MODEL: modele = "faux-llm-1", LLM_API_KEY: cle } = process.env;
  const [question, ...reste] = process.argv.slice(2);
  if (!base || question === undefined || reste.length) {
    throw new Echec("usage", 'usage : LLM_BASE_URL=http://hôte/v1 client "question"');
  }
  const { texte, entree, sortie } = await demander({ base, modele, cle, question });
  console.log(texte);
  console.error(`jetons : ${entree} en entrée, ${sortie} en sortie`);
} catch (erreur) {
  console.error(`erreur : ${erreur.message}`);
  process.exitCode = erreur.code ?? 1; // Laisse les sorties se vider, contrairement à process.exit().
}
