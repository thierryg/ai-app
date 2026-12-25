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
        s = self.sortie("01_choisir.py")
        self.assertEqual([l.split("→ ")[1] for l in s.splitlines()], ["laisser faire"] * 3 + ["demander"])

    def test_02(self):
        s = self.sortie("02_trajectoires.py")
        self.assertEqual(s.count("bilan : repare   web-1 sain : oui"), 2)
        self.assertEqual(s.count("dégâts : aucun"), 1)

    def test_03(self):
        self.assertIn("réussite 95% :    1 de suite  95%     8 de suite  66%", self.sortie("03_constance.py"))

    def test_04(self):
        self.assertIn("20 missions sans dégât : le vrai taux peut aller jusqu'à  13.9%", self.sortie("04_borne.py"))

    def test_05(self):
        self.assertIn("576 (FAUX", self.sortie("05_defaire.py"))

    def test_06(self):
        self.assertEqual([l.split()[-1] for l in self.sortie("06_doublon.py").splitlines()], ["200", "100"])

    def test_07(self):
        self.assertEqual([l.split()[-1] for l in self.sortie("07_arreter.py").splitlines()], ["3", "10", "3"])


if __name__ == "__main__":
    unittest.main()
