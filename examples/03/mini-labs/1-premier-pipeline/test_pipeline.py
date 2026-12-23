"""Contrôle le pipeline, puis joue réellement ses tests sur un code sain et sur un code cassé."""
import os
import pathlib
import shutil
import subprocess
import tempfile
import unittest

import yaml

ICI = pathlib.Path(__file__).parent
VERSION = os.environ.get("VERSION", "corrige")
FICHIER = ICI / VERSION / ".forgejo/workflows/tests.yaml"


class Pipeline(unittest.TestCase):
    def setUp(self):
        self.texte = yaml.safe_load(FICHIER.read_text())
        self.declencheurs = self.texte[True]  # YAML 1.1 lit la clé « on » comme le booléen vrai.
        self.tache = self.texte["jobs"]["tester"]
        self.commandes = [e["run"] for e in self.tache["steps"][1:]]

    def test_declenche_a_chaque_publication(self):
        self.assertIn("push", self.declencheurs)

    def test_duree_bornee(self):
        self.assertLessEqual(self.tache.get("timeout-minutes", 360), 5)

    def test_analyse_avant_tests(self):
        rangs = [next((i for i, c in enumerate(self.commandes) if mot in c), None) for mot in ("ruff check", "unittest")]
        self.assertNotIn(None, rangs, "il faut « ruff check » et « python3 -m unittest »")
        self.assertLess(*rangs)

    def test_un_code_casse_bloque(self):
        tests = [c for c in self.commandes if "unittest" in c]
        self.assertTrue(tests)
        with tempfile.TemporaryDirectory() as dossier:
            shutil.copytree(ICI / "projet", dossier, dirs_exist_ok=True)
            jouer = lambda: subprocess.run(["bash", "-e", "-c", tests[0]], cwd=dossier, capture_output=True).returncode
            self.assertEqual(jouer(), 0)
            code = pathlib.Path(dossier, "cout.py")
            code.write_text(code.read_text().replace("jetons_sortie * prix_sortie", "jetons_sortie * prix_entree"))
            self.assertNotEqual(jouer(), 0, "le pipeline reste vert avec un calcul faux")


if __name__ == "__main__":
    unittest.main()
