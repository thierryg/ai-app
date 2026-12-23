import json
import pathlib
import re
import subprocess
import sys
import unittest

ICI = pathlib.Path(__file__).parent


def lancer(nom):
    return subprocess.run([sys.executable, str(ICI / nom)], capture_output=True, text=True, check=True, timeout=60).stdout


class Exemples(unittest.TestCase):
    def test_01(self):
        sortie = lancer("01_pipeline.py")
        self.assertEqual(sortie.count("sautée"), 2)
        self.assertLess(float(re.search(r"en ([\d.]+) s", sortie)[1]), 0.8)  # Bien moins que 0,8 s en série.

    def test_02(self):
        lignes = lancer("02_empreinte.py").splitlines()
        self.assertTrue(lignes[1].endswith("code jamais testé"))
        self.assertTrue(lignes[2].endswith("code correct"))

    def test_03(self):
        self.assertEqual(re.findall(r"(rien|\d+) (?:à|action)", lancer("03_gitops.py")), ["2", "rien", "1", "1", "1"])

    def test_04(self):
        sortie = lancer("04_budget_erreur.py")
        self.assertIn("3000 échecs", sortie)
        self.assertIn("vitesse 10.0, budget vide en 3 jours", sortie)

    def test_05(self):
        self.assertRegex(lancer("05_echantillon.py"), r"1% +299 +18%")

    def test_06(self):
        self.assertEqual(re.findall(r"livraison.* ([\d.]+)$", lancer("06_dora.py"), re.M)[:1], ["109.00"])
        donnees = json.loads((ICI.parent / "donnees/deploiements.json").read_text())
        self.assertIn("fictives", donnees["note"])

    def test_07(self):
        self.assertRegex(lancer("07_barriere_prompt.py"), r"dégradé, 70 % juste +70% +2%")


if __name__ == "__main__":
    unittest.main()
