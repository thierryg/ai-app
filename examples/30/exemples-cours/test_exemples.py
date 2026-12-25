"""Les exemples du cours disent ce que le cours affirme."""
import pathlib
import subprocess
import sys
import unittest

ICI = pathlib.Path(__file__).resolve().parent


class Exemples(unittest.TestCase):
    def sortie(self, nom):
        r = subprocess.run([sys.executable, str(ICI / nom)], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout

    def test_01(self):
        s = self.sortie("01_seuil.py").splitlines()
        self.assertEqual([l.count("MANQUÉE") for l in s], [0, 1, 1])
        self.assertIn("12 heures de fausse alerte", s[0])

    def test_02(self):
        self.assertIn("mesure 300 : à  0.6 écarts-types de la moyenne, à 44.5 écarts habituels", self.sortie("02_mediane.py"))

    def test_03(self):
        self.assertIn("  7 relevés anormaux sur 7200, détecteur juste à 99.00% :   72 fausses alertes, et   9%", self.sortie("03_rares.py"))

    def test_04(self):
        self.assertIn("1 de suite :  87 fausses", self.sortie("04_suite.py"))

    def test_05(self):
        s = self.sortie("05_regrouper.py").splitlines()
        self.assertEqual([l.count("[") for l in s], [0, 2, 3])

    def test_06(self):
        self.assertIn("base 34%, api 33%, boutique 32%", self.sortie("06_premier.py"))

    def test_07(self):
        s = self.sortie("07_budget.py")
        self.assertIn("14.4 fois trop vite, budget épuisé en   50.0 h → réveiller", s)
        self.assertEqual([s.count("→ " + g) for g in ("rien", "ouvrir", "réveiller")], [1, 1, 3])

    def test_08(self):
        self.assertIn("notre plateforme        DevOps, MLOps, LLMOps, AgentOps, AIOps", self.sortie("08_cycles.py"))


if __name__ == "__main__":
    unittest.main()
