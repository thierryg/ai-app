import pathlib
import subprocess
import sys
import unittest

ICI = pathlib.Path(__file__).resolve().parent


def lancer(nom):
    return subprocess.run([sys.executable, str(ICI / nom)], capture_output=True, text=True, check=True, timeout=60).stdout


class Exemples(unittest.TestCase):
    def test_exigence(self):
        self.assertEqual([l.split()[0] for l in lancer("01_exigence.py").splitlines() if not l.startswith(" ")],
                         ["refusée", "acceptée", "refusée", "acceptée", "acceptée"])

    def test_choix(self):
        s = lancer("02_choix.py")
        self.assertIn("gagnant : modèle local", s)
        self.assertIn("« données chez nous » passe de 3 à 2 : API hébergée", s)

    def test_couts(self):
        s = lancer("03_couts.py")
        self.assertIn("égalité à 115 200", s)
        self.assertIn("sans compter les heures : 72 000", s)

    def test_menaces(self):
        self.assertEqual([l.split()[0] for l in lancer("04_menaces.py").splitlines()], ["promise", "ouverte", "prouvée", "prouvée", "prouvée"])

    def test_charge(self):
        p = [float(l.split("%")[1].split()[2]) for l in lancer("05_charge.py").splitlines()[1:]]
        self.assertEqual(p, sorted(p))
        self.assertGreater(p[-1], 10 * p[0])

    def test_planning(self):
        self.assertIn("seul : 16 h   à plusieurs, au mieux : 9.0 h", lancer("06_planning.py"))


if __name__ == "__main__":
    unittest.main()
