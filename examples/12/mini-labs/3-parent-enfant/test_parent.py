import importlib
import os
import unittest

m = importlib.import_module(os.environ.get("MODULE", "corrige"))
PARENTS = {"a": "Vol. Déclarez le vol. Le poste est effacé à distance.", "b": "Panne. Le poste est remplacé demain.\nLe bureau est perdu"}


class Parent(unittest.TestCase):
    def test_enfants(self):
        self.assertEqual(m.enfants(PARENTS), [("a", "Vol."), ("a", "Déclarez le vol."), ("a", "Le poste est effacé à distance."),
                                              ("b", "Panne."), ("b", "Le poste est remplacé demain."), ("b", "Le bureau est perdu")])

    def test_parents_distincts(self):
        """Trois enfants du même parent ne donnent qu'un résultat."""
        self.assertEqual(m.chercher("vol du poste effacé à distance", PARENTS), ["a", "b"])
        self.assertEqual(m.chercher("bureau perdu", PARENTS), ["b"])

    def test_rien_en_commun(self):
        self.assertEqual(m.chercher("imprimante", PARENTS), [])

    def test_corpus_reel(self):
        parents = m.sections()
        trouve = parents[m.chercher("Combien d'appareils chaque personne peut-elle enregistrer ?", parents, 1)[0]]
        self.assertIn("trois appareils", trouve)
        self.assertIn("60 jours", trouve)            # Le parent apporte ce qui entoure la phrase.
