"""Chaque relance a lieu dans un NOUVEAU processus, un autre jour : c'est ainsi que les écarts se voient."""
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest

ICI = pathlib.Path(__file__).resolve().parent
PROGRAMME = """
import datetime, importlib, json, os, sys
sys.path[:0] = [sys.argv[1], sys.argv[2]]
from moteur import Moteur
module = importlib.import_module(sys.argv[3])
base, mourir_a, jour = sys.argv[4], int(sys.argv[5]), int(sys.argv[6])
class Date(datetime.datetime):
    @classmethod
    def now(cls, tz=None): return cls(2027, 3, jour)
module.datetime.datetime = Date
faits = []
def agir(quoi):
    faits.append(quoi)
    if len(faits) == mourir_a: os._exit(137)
    with open(base + ".faits", "a") as f: f.write(quoi + "\\n")
    return len(quoi)
print(json.dumps(Moteur(base).lancer("r-1", module.rapport, ["web", "api", "base", "cache", "file"], agir, agir)))
"""


def lancer(base, mourir_a, jour, graine):
    return subprocess.run([sys.executable, "-c", PROGRAMME, str(ICI), str(ICI.parents[1] / "exemples-cours"), os.environ.get("MODULE", "corrige"),
                           base, str(mourir_a), str(jour)], capture_output=True, text=True, env={**os.environ, "PYTHONHASHSEED": str(graine)})


class Determinisme(unittest.TestCase):
    def test_mourir_partout_puis_reprendre(self):
        for graine, mourir_a in enumerate(range(1, 8), 1):
            with self.subTest(mourir_a=mourir_a), tempfile.TemporaryDirectory() as dossier:
                base = f"{dossier}/j.sqlite"
                premier = lancer(base, mourir_a, 6, graine)                  # Samedi 6 mars 2027.
                self.assertEqual(premier.returncode, 137, premier.stderr)
                second = lancer(base, 0, 8, graine + 100)                    # Relancé le lundi 8.
                self.assertEqual(second.returncode, 0, second.stderr.strip().splitlines()[-1:])
                faits = pathlib.Path(base + ".faits").read_text().split("\n")[:-1]
                self.assertEqual(len(faits), len(set(faits)), faits)
                # Cinq mesures et un envoi. Le rappel n'existe que si le samedi avait déjà été noté avant la panne.
                self.assertEqual(len(faits), 7 if mourir_a == 7 else 6, faits)
                self.assertIn("rapport " + json.loads(second.stdout)["numero"], faits)


if __name__ == "__main__":
    unittest.main()
