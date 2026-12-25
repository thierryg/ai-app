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
        noms = [l[26:40].strip() for l in self.sortie("01_sceller.py").splitlines()]
        self.assertEqual((noms[0], noms[0]), (noms[1], noms[4]))
        self.assertEqual(len(set(noms)), 3)

    def test_02(self):
        s = self.sortie("02_fideliser.py")
        self.assertIn("573 personnes sur 1000 voient les DEUX", s)
        self.assertIn("497 personnes, dont 106 des 106", s)

    def test_03(self):
        lignes = [l.split() for l in self.sortie("03_attendre.py").splitlines()[1:]]
        self.assertEqual([(l[0], l[1]) for l in lignes], [("20", "31"), ("50", "10"), ("100", "2"), ("200", "0")])

    def test_04(self):
        self.assertIn("expressions exactes  attaques arrêtées 2 sur 6   questions normales refusées 0 sur 6", self.sortie("04_filtrer.py"))

    def test_05(self):
        self.assertEqual(self.sortie("05_rejouer.py").count("autre demande"), 3)

    def test_06(self):
        self.assertIn("passage trouvé, mal lu", self.sortie("06_situer.py"))

    def test_07(self):
        s = self.sortie("07_ecouter.py")
        self.assertIn("342, dont 60 mauvais", s)
        self.assertIn("82%", s)


if __name__ == "__main__":
    unittest.main()
