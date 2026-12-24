"""La console peut mourir, le service aussi, la salle aussi. L'action a lieu une fois."""
import asyncio
import json
import os
import pathlib
import socket
import subprocess
import sys
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request

from temporalio.testing import WorkflowEnvironment
from temporalio.worker import Worker

ICI = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(ICI), str(ICI.parents[1] / "examples/18/monde")]
import monde  # noqa: E402
import operations  # noqa: E402

ORDRE = {"outil": "redemarrer", "arguments": {"service": "cache"}, "version": 1}


def port_libre():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class Operations(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dossier, cls.temporal = tempfile.TemporaryDirectory(), port_libre()
        cls.moteur = subprocess.Popen(["temporal", "server", "start-dev", "--headless", "--log-level", "never", "--port", str(cls.temporal)],
                                      cwd=cls.dossier.name, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        while subprocess.run(["temporal", "operator", "cluster", "health", "--address", f"127.0.0.1:{cls.temporal}"], capture_output=True).returncode:
            time.sleep(0.2)

    @classmethod
    def tearDownClass(cls):
        cls.moteur.terminate()
        cls.moteur.wait()
        cls.dossier.cleanup()

    def setUp(self):
        self.port_salle, self.port = port_libre(), port_libre()
        self.serveur, self.monde = monde.servir(self.port_salle)
        self.addCleanup(lambda: (self.serveur.shutdown(), self.serveur.server_close()))
        self.service = None
        self.demarrer()
        self.addCleanup(self.tuer)
        self.cle = f"{self._testMethodName}-{self.port}"

    def demarrer(self):
        # Une file par test : sinon, la surveillance lancée par le test précédent se poursuit dans celui-ci. Elle est durable, elle aussi.
        self.service = subprocess.Popen([sys.executable, str(ICI / "operations.py"), str(self.port)], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True,
                                        env={**os.environ, "SALLE_URL": f"http://127.0.0.1:{self.port_salle}", "PATIENCE": "4", "FILE": f"f{self.port}", "TEMPORAL_ADDRESS": f"127.0.0.1:{self.temporal}"})
        self.assertIn("prêt", self.service.stdout.readline())

    def tuer(self):
        self.service.kill()
        self.service.communicate()

    def poster(self, chemin, corps, **entetes):
        requete = urllib.request.Request(f"http://127.0.0.1:{self.port}{chemin}", json.dumps(corps).encode(), {"Content-Type": "application/json", **entetes})
        try:
            with urllib.request.urlopen(requete, timeout=30) as r:
                return r.status, json.load(r)
        except urllib.error.HTTPError as erreur:
            return erreur.code, json.load(erreur)

    def agir(self, ordre=ORDRE):
        return self.poster("/actions", ordre, **{"Idempotency-Key": self.cle})

    def test_meme_interface_que_la_salle(self):
        self.assertEqual(self.poster("/outils/lister_services", {})[1]["resultat"]["cache"], "arrêté")
        self.assertEqual(self.poster("/apercu", {k: ORDRE[k] for k in ("outil", "arguments")})[1]["version"], 1)
        self.assertEqual(self.poster("/actions", ORDRE)[0], 400)
        self.assertEqual(self.agir({**ORDRE, "version": 9})[0], 409)
        self.assertEqual(self.monde.effets, [])

    def test_deux_demandes_une_action(self):
        self.assertEqual(self.agir(), (200, {"resultat": "cache redémarré"}))
        self.assertEqual(self.agir(), (200, {"resultat": "cache redémarré"}))
        self.assertEqual(len(self.monde.effets), 1)

    def test_reponse_perdue(self):
        self.monde.perdre = 1
        self.assertEqual(self.agir()[0], 200)
        self.assertEqual(len(self.monde.effets), 1)

    def test_salle_injoignable_puis_service_tue(self):
        """Personne ne répond, puis le service meurt. La salle revient, le service aussi : l'ordre donné est exécuté."""
        self.serveur.shutdown()
        self.serveur.server_close()
        with self.assertRaises(OSError):
            self.agir()                                    # La console écrira « résultat inconnu ».
        self.tuer()
        self.serveur, self.monde = monde.servir(self.port_salle)
        self.demarrer()
        fin = time.time() + 40
        while not self.monde.effets and time.time() < fin:
            time.sleep(0.1)
        self.assertEqual(self.monde.effets, [{k: ORDRE[k] for k in ("outil", "arguments")}])
        self.assertEqual(self.agir()[0], 200)
        self.assertEqual(len(self.monde.effets), 1)


class Surveillance(unittest.IsolatedAsyncioTestCase):
    async def test_une_rechute_previent_l_astreinte(self):
        """Trente secondes de surveillance, sans les attendre : le serveur de test avance l'horloge tout seul."""
        serveur, salle = monde.servir()
        operations.SALLE = f"http://127.0.0.1:{serveur.server_port}"
        import concurrent.futures
        async with await WorkflowEnvironment.start_time_skipping(test_server_existing_path="/usr/local/bin/temporal-test-server") as env:
            with concurrent.futures.ThreadPoolExecutor(4) as fils:
                async with Worker(env.client, task_queue="t", workflows=[operations.Intervention], activities=[operations.demander_a_la_salle], activity_executor=fils):
                    vigile = threading.Thread(target=self.rechuter, args=(salle,))
                    vigile.start()
                    debut = time.monotonic()
                    await env.client.execute_workflow(operations.Intervention.run, ORDRE, id="i-1", task_queue="t")
                    self.assertLess(time.monotonic() - debut, 8)
                    await asyncio.to_thread(vigile.join)
        serveur.shutdown()
        serveur.server_close()
        self.assertEqual([e["outil"] for e in salle.effets], ["redemarrer", "envoyer_message"])
        self.assertIn("arrêté", salle.effets[1]["arguments"]["texte"])

    @staticmethod
    def rechuter(salle):
        while not salle.effets:
            time.sleep(0.001)
        salle.services["cache"]["etat"] = "arrêté"


if __name__ == "__main__":
    unittest.main()
