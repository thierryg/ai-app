"""Chaque exemple s'exécute, et affiche ce que le cours en dit."""
import pathlib
import subprocess
import sys
import unittest

ICI = pathlib.Path(__file__).resolve().parent
ATTENDU = {"01_deux_lancers": "34% du temps", "02_regle_naive": "En vingt-deux jours.            faux      ERREUR   ERREUR   ok",
           "03_accord_du_juge": "dû au hasard 90%   kappa 0.00", "04_biais_du_juge": "invention  placée en B :  67 sur 84",
           "05_intervalle": "+7.4%   de -1.3% à +16.1%", "06_combien_de_cas": "+10 %, de -9% à +29%"}


class Exemples(unittest.TestCase):
    def test_sorties(self):
        for nom, extrait in ATTENDU.items():
            with self.subTest(nom):
                r = subprocess.run([sys.executable, str(ICI / f"{nom}.py")], text=True, capture_output=True)
                self.assertEqual(r.returncode, 0, r.stderr)
                self.assertIn(extrait, r.stdout)


if __name__ == "__main__":
    unittest.main()
