"""Chaque exemple s'exécute, et affiche ce que le cours en dit."""
import pathlib
import subprocess
import sys
import unittest

ICI = pathlib.Path(__file__).resolve().parent
ATTENDU = {"01_arbre": "propre  6.1 s", "02_centiles": "6.00 s exactement, 7.68 s", "03_double_compte": "9000 jetons d'entrée   0.00408 €",
           "04_traceparent": "nouvelle trace", "05_cardinalite": "18 360 000", "06_echantillon": "112 erreurs sur 112"}


class Exemples(unittest.TestCase):
    def test_sorties(self):
        for nom, extrait in ATTENDU.items():
            with self.subTest(nom):
                r = subprocess.run([sys.executable, str(ICI / f"{nom}.py")], text=True, capture_output=True)
                self.assertEqual(r.returncode, 0, r.stderr)
                self.assertIn(extrait, r.stdout)


if __name__ == "__main__":
    unittest.main()
