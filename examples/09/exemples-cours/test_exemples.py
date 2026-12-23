"""Chaque exemple s'exécute, et affiche ce que le cours en dit."""
import pathlib
import subprocess
import sys
import unittest

ICI = pathlib.Path(__file__).parent
ATTENDU = {"01_prix": "0.40 $", "02_reserver": "réserver, puis régler : 30 dépensés", "03_repli": "requêtes ralenties 60/60",
           "04_semantique": "SERVIE DU CACHE    attendu : autre réponse", "05_seuil": "impossible avec cette machine",
           "06_cascade": "90%"}


class Exemples(unittest.TestCase):
    def test_sorties(self):
        for nom, extrait in ATTENDU.items():
            with self.subTest(nom):
                r = subprocess.run([sys.executable, ICI / f"{nom}.py"], text=True, capture_output=True, check=True)
                self.assertIn(extrait, r.stdout)


if __name__ == "__main__":
    unittest.main()
