"""Un accord attendu trois jours, testé en quelques secondes : le serveur de test avance l'horloge dès que plus rien ne se passe."""
import concurrent.futures
import os
import pathlib
import sys
import threading
import time
import unittest
from datetime import timedelta

RACINE = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(RACINE / "solution/python3"), str(RACINE / "agence")]
import agence  # noqa: E402

SERVEUR = agence.servir()
os.environ["AGENCE"] = f"http://127.0.0.1:{SERVEUR.server_port}"
os.environ.pop("MODELE_URL", None)

import activites  # noqa: E402
from temporalio.testing import WorkflowEnvironment  # noqa: E402
from temporalio.worker import Worker  # noqa: E402
from voyage import Voyage  # noqa: E402

ROME = {"texte": "Congrès à Rome, 4 nuits."}


class TroisJours(unittest.IsolatedAsyncioTestCase):
    @classmethod
    def setUpClass(cls):
        threading.Thread(target=SERVEUR.serve_forever, daemon=True).start()

    async def jouer(self, scenario):
        async with await WorkflowEnvironment.start_time_skipping(test_server_existing_path="/usr/local/bin/temporal-test-server") as env:
            with concurrent.futures.ThreadPoolExecutor(4) as fils:
                async with Worker(env.client, task_queue="t", workflows=[Voyage], activity_executor=fils,
                                  activities=[activites.demander_modele, activites.chercher, activites.faire, activites.annuler]):
                    voyage = await env.client.start_workflow(Voyage.run, ROME, id=self._testMethodName, task_queue="t")
                    return await scenario(env, voyage)

    async def test_personne_ne_repond(self):
        async def scenario(env, voyage):
            debut, avant = time.monotonic(), await env.get_current_time()
            rendu = await voyage.result()
            self.assertEqual(rendu["etat"], "expiré")
            self.assertGreaterEqual(await env.get_current_time() - avant, timedelta(days=3))
            self.assertLess(time.monotonic() - debut, 10)
        await self.jouer(scenario)

    async def test_ana_repond_le_deuxieme_jour(self):
        async def scenario(env, voyage):
            await env.sleep(timedelta(days=2))
            self.assertEqual(await voyage.query(Voyage.ou_en_est), "attend l'accord")
            await voyage.signal(Voyage.decider, {"accord": True, "par": "ana"})
            self.assertEqual((await voyage.result())["etat"], "réservé")
        await self.jouer(scenario)


if __name__ == "__main__":
    unittest.main()
