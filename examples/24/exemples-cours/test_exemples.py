"""Chaque exemple s'exécute, et affiche ce que le cours en dit."""
import pathlib
import subprocess
import sys
import unittest

ICI = pathlib.Path(__file__).resolve().parent
ATTENDU = {"01_classer": "exception     emploi, point 4", "02_calendrier": "dans 342 j  haut risque, annexe III", "03_ordre_des_risques": "4·1  refus injuste d'un crédit",
           "04_equite_par_groupe": "30.0%           37.5%", "05_ou_est_la_donnee": "modèle ajusté", "06_humain_ou_tampon": "machine suivie 100% → tampon"}


class Exemples(unittest.TestCase):
    def test_sorties(self):
        for nom, extrait in ATTENDU.items():
            with self.subTest(nom):
                r = subprocess.run([sys.executable, str(ICI / f"{nom}.py")], text=True, capture_output=True)
                self.assertEqual(r.returncode, 0, r.stderr)
                self.assertIn(extrait, r.stdout)


if __name__ == "__main__":
    unittest.main()
