"""SOLUTION=…/depart python3 -m unittest discover -s mini-labs/1-classer/tests"""
import json
import os
import pathlib
import unittest

LUES = json.loads((pathlib.Path(os.environ["SOLUTION"]) / "reponses.json").read_text(encoding="utf-8"))
JUSTES = {"caisse": ("déployeur", "interdit", "5"), "credit": ("fournisseur", "haut risque", "iii"), "chatbot": ("fournisseur", "transparence", "50"),
          "antispam": ("déployeur", "minimal", ""), "depot": ("déployeur", "exception", "6"), "orientation": ("fournisseur", "haut risque", "iii")}


class Classer(unittest.TestCase):
    def test_reponses(self):
        for nom, (role, classe, texte) in JUSTES.items():
            with self.subTest(nom):
                r = LUES[nom]
                self.assertEqual((r["role"], r["classe"]), (role, classe))
                self.assertIn(texte, r["texte"].lower())
                self.assertGreater(len(r["raison"]), 30, "une phrase, pas un mot")


if __name__ == "__main__":
    unittest.main()
