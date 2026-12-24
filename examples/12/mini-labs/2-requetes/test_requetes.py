import importlib
import json
import os
import unittest

m = importlib.import_module(os.environ.get("MODULE", "corrige"))


def modele(reponse):
    return lambda consigne, texte: reponse if isinstance(reponse, str) else json.dumps({"recherches": reponse})


class Requetes(unittest.TestCase):
    def test_nettoyage(self):
        self.assertEqual(m.preparer("q", [], modele(["a ", "a", "", "b", "c", "d"])), ["a", "b", "c"])

    def test_pannes(self):
        """JSON coupé, liste vide, mauvais type : on cherche quand même, avec la question d'origine."""
        for mauvaise in ('{"recherches": ["a', [], '{"autre": 1}', "null", '{"recherches": null}'):
            with self.subTest(mauvaise):
                self.assertEqual(m.preparer("q", [], modele(mauvaise)), ["q"])

    def test_le_modele_recoit_l_historique(self):
        recu = []
        m.preparer("Et la P3 ?", ["Délai d'une alerte P1 ?"], lambda c, t: recu.append(t) or '{"recherches": ["x"]}')
        self.assertIn("P1", recu[0])
        self.assertIn("Et la P3 ?", recu[0])

    def test_tour_de_role(self):
        self.assertEqual(m.tour_de_role([["a", "b", "c"], ["x", "a", "y"]], 4), ["a", "x", "b", "c"])
        self.assertEqual(m.tour_de_role([[], ["x"]], 4), ["x"])
        self.assertEqual(m.tour_de_role([], 4), [])
