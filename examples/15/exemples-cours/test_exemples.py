"""Chaque exemple s'exécute, et montre bien ce que le cours annonce."""
import pathlib
import subprocess
import sys
import unittest

ICI = pathlib.Path(__file__).parent
ATTENDUS = [("01_trois_choses.py", "Souvenirs : serveur préféré = atlas"),
            ("02_fenetre.py", "  somme  274500     51750       62550"),
            ("03_tue.py", "après l'effet                        2                 1                 1"),
            ("03_tue.py", "après l'intention                    1                 0                 1"),
            ("04_faits_dates.py", "le 2026-03-15 ? Lyon"),
            ("05_rappel.py", "1.49   Atlas est sauvegardé chaque nuit"),
            ("06_effacer.py", "… et journal vidé                  lignes : 0   traces : aucune")]


class Exemples(unittest.TestCase):
    def test_sorties(self):
        for fichier, attendu in ATTENDUS:
            with self.subTest(fichier):
                r = subprocess.run([sys.executable, ICI / fichier], capture_output=True, text=True, timeout=120)
                self.assertIn(attendu, r.stdout, r.stderr[-800:])


if __name__ == "__main__":
    unittest.main()
