"""Chaque exemple s'exécute, et affiche ce que le cours en dit."""
import pathlib
import subprocess
import sys
import unittest

ICI = pathlib.Path(__file__).parent
ATTENDU = {"01_messages": "22 h 05", "02_validation": "lignes : integer attendu", "03_shell": "['état de web', 'PIRATÉ']",
           "04_parallele": "ensemble    0.3 s ['web : actif', 'base : actif', 'cache : actif']",
           "05_idempotence": "avec clé : ticket n° 1 annoncé, 1 créé(s)", "06_droits": "ne pas donner cet outil"}


class Exemples(unittest.TestCase):
    def test_sorties(self):
        for nom, extrait in ATTENDU.items():
            with self.subTest(nom):
                r = subprocess.run([sys.executable, ICI / f"{nom}.py"], text=True, capture_output=True, check=True)
                self.assertIn(extrait, r.stdout)


if __name__ == "__main__":
    unittest.main()
