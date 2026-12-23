import importlib
import json
import os
import pathlib
import sys
import unittest

ICI = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(ICI))
controler = importlib.import_module(os.environ.get("MODULE", "corrige")).controler
SCHEMA = json.loads((ICI.parents[1] / "donnees/incident.schema.json").read_text(encoding="utf-8"))
BON = {"service": "nginx", "gravite": "haute", "hote": None, "port": 443}


class Tests(unittest.TestCase):
    def refuse(self, chemin, **changement):
        erreurs = controler(BON | changement, SCHEMA)
        self.assertEqual(len(erreurs), 1, erreurs)
        self.assertTrue(erreurs[0].startswith(chemin + " "), erreurs)

    def test_valide(self):
        self.assertEqual(controler(BON, SCHEMA), [])

    def test_type(self):
        self.refuse("$.hote", hote=3)
        self.assertEqual(len(controler([], SCHEMA)), 1)

    def test_vrai_n_est_pas_un_entier(self):
        self.refuse("$.port", port=True)

    def test_liste_de_valeurs(self):
        self.refuse("$.gravite", gravite="critique")

    def test_bornes(self):
        self.refuse("$.port", port=70000)
        self.refuse("$.port", port=0)
        self.refuse("$.service", service="")

    def test_champs(self):
        self.refuse("$.note", note="en trop")
        self.assertEqual(len(controler({}, SCHEMA)), 4)

    def test_tableau(self):
        erreurs = controler([BON, BON | {"port": -1}], {"type": "array", "items": SCHEMA})
        self.assertEqual([e.split(" ")[0] for e in erreurs], ["$[1].port"])
