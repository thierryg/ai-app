"""Chaque exemple s'exécute, et affiche ce que le cours annonce."""
import pathlib
import subprocess
import sys
import unittest

ICI = pathlib.Path(__file__).parent
ATTENDU = {"01_flux.py": "texte assemblé : \"C'est tout\"", "02_masque.py": 'résultat : "haute"',
           "03_utf8.py": "Échec réseau 😀", "04_tronque.py": "'port': 543}", "05_quota.py": "Retry-After",
           "06_conversation.py": "entrée cumulée"}


class Exemples(unittest.TestCase):
    def test_tous(self):
        for nom, extrait in ATTENDU.items():
            r = subprocess.run([sys.executable, ICI / nom], capture_output=True, text=True, timeout=60)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn(extrait, r.stdout, nom)
