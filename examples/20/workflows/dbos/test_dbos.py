import json
import os
import pathlib
import subprocess
import sys
import tempfile
import threading
import time
import unittest

ICI = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(ICI.parents[1] / "agence"))
import agence  # noqa: E402

LYON = {"train": "T-LYO", "hotel": "H-LYO", "nuits": 2, "total": 276}
ROME = {"train": "T-ROM", "hotel": "H-ROM", "nuits": 4, "total": 1080}


class SansServeur(unittest.TestCase):
    def setUp(self):
        dossier = tempfile.TemporaryDirectory()
        self.addCleanup(dossier.cleanup)
        self.base = f"{dossier.name}/d.sqlite"
        self.agence = agence.servir()
        threading.Thread(target=self.agence.serve_forever, daemon=True).start()
        self.addCleanup(self.agence.server_close)
        self.addCleanup(self.agence.shutdown)

    def programme(self, *arguments):
        return subprocess.Popen([sys.executable, str(ICI / "voyage_dbos.py"), self.base, *arguments], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                                env={**os.environ, "AGENCE": f"http://127.0.0.1:{self.agence.server_port}"})

    def finir(self, programme):
        sortie, erreurs = programme.communicate(timeout=60)
        self.assertEqual(programme.returncode, 0, erreurs[-1500:])
        return sortie.split("\n")[-2]

    def reserve(self):
        return tuple(len(self.agence.agence.etat()[a]) for a in ("trains", "hotels", "paiements"))

    def test_petit_voyage(self):
        self.assertEqual(self.finir(self.programme("lancer", "v-1", json.dumps(LYON))), "réservé")
        self.assertEqual(self.reserve(), (1, 1, 1))

    def test_carte_refusee(self):
        self.agence.agence.remettre({"refus": {"paiements": 402}})
        self.assertEqual(self.finir(self.programme("lancer", "v-1", json.dumps(LYON))), "annulé")
        self.assertEqual(self.reserve(), (0, 0, 0))
        self.assertEqual(self.agence.agence.appels.count("paiements"), 1)

    def test_tue_pendant_une_action(self):
        self.agence.agence.remettre({"lenteurs": {"hotels": 2}})
        p = self.programme("lancer", "v-1", json.dumps(LYON))
        while "hotels" not in self.agence.agence.appels:
            self.assertIsNone(p.poll())
            time.sleep(0.05)
        p.kill()
        p.communicate()
        self.assertEqual(self.finir(self.programme("reprendre", "v-1")), "réservé")
        self.assertEqual(self.reserve(), (1, 1, 1))
        self.assertEqual(self.agence.agence.appels.count("trains"), 1)

    def test_accord_donne_pendant_l_arret(self):
        p = self.programme("lancer", "v-1", json.dumps(ROME))
        p.stdout.readline()
        time.sleep(1)
        p.kill()
        p.communicate()
        self.finir_simple(self.programme("decider", "v-1", json.dumps({"accord": True, "par": "ana"})))
        self.assertEqual(self.finir(self.programme("reprendre", "v-1")), "réservé")

    def finir_simple(self, programme):
        _, erreurs = programme.communicate(timeout=60)
        self.assertEqual(programme.returncode, 0, erreurs[-1500:])


if __name__ == "__main__":
    unittest.main()
