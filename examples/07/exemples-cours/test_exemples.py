"""Chaque exemple s'exécute, et affiche ce que le cours en dit."""
import pathlib
import subprocess
import sys
import unittest

ICI = pathlib.Path(__file__).parent
ATTENDU = {"01_couches": "documents", "02_budget": "impossible : il manque 154 jetons", "03_empreinte": "seul mot. '",
           "04_signe": " 5 gagnés, 0 perdus : p = 0.0625", "05_vainqueur": "100", "06_gabarit": "&lt;/message>"}


class Exemples(unittest.TestCase):
    def test_sorties(self):
        for nom, extrait in ATTENDU.items():
            with self.subTest(nom):
                r = subprocess.run([sys.executable, ICI / f"{nom}.py"], text=True, capture_output=True, check=True)
                self.assertIn(extrait, r.stdout)


if __name__ == "__main__":
    unittest.main()
