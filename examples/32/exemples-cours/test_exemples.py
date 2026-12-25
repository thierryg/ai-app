import pathlib
import subprocess
import sys
import unittest

ICI = pathlib.Path(__file__).resolve().parent


def lancer(nom):
    return subprocess.run([sys.executable, str(ICI / nom)], capture_output=True, text=True, check=True, timeout=60).stdout


class Exemples(unittest.TestCase):
    def test_image(self):
        s = lancer("01_image_en_jetons.py")
        self.assertIn("60 x 34       2040   14.0 points", s)
        self.assertEqual(s.count("illisible"), 1)

    def test_son(self):
        s = lancer("02_son_en_image.py")
        self.assertIn("2000 Hz |.........+######", s)
        self.assertIn("1500 positions", s)

    def test_taux(self):
        self.assertEqual([l[:2].strip() for l in lancer("03_taux_d_erreur.py").splitlines()], ["1", "2", "3"])

    def test_diffusion(self):
        s = lancer("04_diffusion.py")
        self.assertIn("#...#\n    .#.#.\n    ..#..\n    .#.#.\n    #...#", s)      # La graine 4 donne un X…
        self.assertTrue(s.rstrip().endswith("#....\n    #####"))                     # … et la consigne, un L.

    def test_latence(self):
        for l in lancer("05_latence.py").splitlines():
            self.assertTrue(l.endswith("première phrase coupée  2.0 s"), l)

    def test_silence(self):
        taux = [int(l.split("%")[0].split()[-1]) for l in lancer("06_silence.py").splitlines()]
        self.assertEqual(taux, sorted(taux, reverse=True))

    def test_provenance(self):
        s = lancer("07_provenance.py")
        for attendu in ("l'image a changé", "falsifiée", "aucune étiquette", "étiquette valable : photographie prise à Lyon"):
            self.assertIn(attendu, s)


if __name__ == "__main__":
    unittest.main()
