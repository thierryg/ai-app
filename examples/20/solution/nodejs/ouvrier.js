// L'ouvrier : il demande du travail au serveur, l'exécute, et rend compte.
//
//   node ouvrier.js                        travaille sur la file « voyages »
//   node ouvrier.js rejouer histoire.json  vérifie que le code actuel sait relire cette histoire
const { readFileSync } = require("node:fs");
const { NativeConnection, Worker, Runtime, DefaultLogger } = require("@temporalio/worker");
const activities = require("./activites.js");

async function principal([mode, fichier]) {
  Runtime.install({ logger: new DefaultLogger("ERROR") });
  const workflowsPath = require.resolve("./voyage.js");
  if (mode === "rejouer") {
    await Worker.runReplayHistory({ workflowsPath }, JSON.parse(readFileSync(fichier, "utf8")));
    return console.log("histoire relue sans écart");
  }
  const connection = await NativeConnection.connect({ address: process.env.TEMPORAL_ADDRESS ?? "127.0.0.1:7233" });
  const ouvrier = await Worker.create({ connection, taskQueue: "voyages", workflowsPath, activities });
  const fin = ouvrier.run();
  console.log("prêt");
  await fin;
}

principal(process.argv.slice(2)).catch((erreur) => { console.error(erreur.message); process.exit(1); });
