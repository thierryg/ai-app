import copy
import importlib
import json
import os
import pathlib
import unittest

m = importlib.import_module(os.environ.get("MODULE", "corrige"))
REFERENCE = json.loads((pathlib.Path(__file__).resolve().parents[2] / "donnees/outils.json").read_text(encoding="utf-8"))


class Contrat(unittest.TestCase):
    def modifie(self, changer):
        contrat = copy.deepcopy(REFERENCE[1])
        changer(contrat["function"])
        return " | ".join(m.defauts(contrat))

    def test_references(self):
        for contrat in REFERENCE[1:]:
            self.assertEqual(m.defauts(contrat), [])

    def test_votre_contrat(self):
        self.assertEqual(m.defauts(m.ETAT_DISQUE), [])
        self.assertIn("chemin", m.ETAT_DISQUE["function"]["parameters"]["properties"])

    def test_defauts(self):
        for mot, changer in {
            "nom": lambda f: f.update(name="Journal"),
            "description": lambda f: f.update(description="Lit un journal."),
            "bornes": lambda f: f["parameters"]["properties"]["lignes"].pop("maximum"),
            "fichier : description": lambda f: f["parameters"]["properties"]["fichier"].pop("description"),
            "required": lambda f: f["parameters"].update(required=["fichier"]),
            "additionalProperties": lambda f: f["parameters"].pop("additionalProperties"),
        }.items():
            with self.subTest(mot):
                self.assertIn(mot, self.modifie(changer))


if __name__ == "__main__":
    unittest.main()
