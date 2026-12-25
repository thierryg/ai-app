import pathlib
import subprocess
import sys
import unittest

ICI = pathlib.Path(__file__).resolve().parent


def lancer(nom):
    return subprocess.run([sys.executable, str(ICI / nom)], capture_output=True, text=True, check=True, timeout=60).stdout


class Exemples(unittest.TestCase):
    def test_chercher(self):
        self.assertIn("solution/python3/relecteur.py", lancer("01_chercher.py"))

    def test_carte(self):
        self.assertIn("heures_dues(minutes)  Toute heure commencée est due.", lancer("02_carte.py"))

    def test_remplacer(self):
        s = lancer("03_remplacer.py")
        for attendu in ("présent 0 fois", "présent 2 fois", "→ fait"):
            self.assertIn(attendu, s)

    def test_precision(self):
        self.assertIn("  7 défauts vus sur  10 : le vrai rappel est entre 40% et 89%", lancer("04_precision.py"))

    def test_preuve(self):
        self.assertEqual([l.split("    ")[-1].strip()[:7] for l in lancer("05_preuve.py").splitlines()], ["écartée", "PROUVÉE", "écartée"])

    def test_reperes(self):
        self.assertEqual([l[32:].split() for l in lancer("06_reperes.py").splitlines()[1:]], [["Réserver", "Effacer", "rien"], ["Réserver", "rien", "rien"], ["Réserver", "Réserver", "rien"]])

    def test_productivite(self):
        self.assertIn("tirage au sort, 2000 tâches   +10%", lancer("07_productivite.py"))


if __name__ == "__main__":
    unittest.main()
