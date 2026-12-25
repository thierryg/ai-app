import json
import pathlib
import subprocess
import sys
import unittest

ICI = pathlib.Path(__file__).resolve().parent


class Incident(unittest.TestCase):
    def test_barriere(self):
        ce_matin = subprocess.run([sys.executable, ICI / "barriere.py"], capture_output=True, text=True)
        corrigee = subprocess.run([sys.executable, ICI / "barriere.py", "--corrige"], capture_output=True, text=True)
        self.assertEqual((ce_matin.returncode, corrigee.returncode), (0, 1))
        self.assertIn("autorisé", ce_matin.stdout)
        self.assertIn("questions ordinaires", corrigee.stdout)

    def test_traces(self):
        accueil = (ICI / "traces.txt").read_text(encoding="utf-8").split("accueil")[1]
        fiches = [l for l in accueil.splitlines() if l.strip().startswith('{"code"')]
        self.assertGreaterEqual(len(fiches), 3)                    # Une question ordinaire reçoit une fiche.
        self.assertEqual(json.loads((ICI / "fabrication.json").read_text(encoding="utf-8"))["rejeu"], 0)


if __name__ == "__main__":
    unittest.main()
