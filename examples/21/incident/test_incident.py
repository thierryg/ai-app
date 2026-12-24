import pathlib
import subprocess
import sys
import unittest

ICI = pathlib.Path(__file__).resolve().parent


class Incident(unittest.TestCase):
    def test_les_chiffres_du_cours(self):
        sortie = subprocess.run([sys.executable, str(ICI / "analyser.py")], capture_output=True, text=True, check=True).stdout
        for extrait in ATTENDUS:
            self.assertIn(extrait, sortie)


ATTENDUS = ("v1 79.0%, v2 86.0%", "suite de conversation      10%     42%     75%     40%", "cas du jeu recopiés dans la consigne v2 : 20")

if __name__ == "__main__":
    unittest.main()
