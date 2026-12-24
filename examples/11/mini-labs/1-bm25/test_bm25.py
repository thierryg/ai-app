import importlib
import os
import unittest

m = importlib.import_module(os.environ.get("MODULE", "corrige"))
DOCUMENTS = ["redémarrer le serveur web", "le serveur de courrier est lent", "le badge est perdu"]


class Bm25(unittest.TestCase):
    def test_rarete(self):
        """Un mot présent partout vaut presque rien, jamais moins que zéro."""
        self.assertAlmostEqual(m.rarete(3, 3), 0.1335, places=4)
        self.assertAlmostEqual(m.rarete(1, 3), 0.9808, places=4)

    def test_scores_a_la_main(self):
        self.assertEqual([round(m.score("serveur lent", d, DOCUMENTS), 3) for d in DOCUMENTS], [0.499, 1.299, 0])

    def test_mot_absent_et_mot_repete(self):
        self.assertEqual(m.score("imprimante", DOCUMENTS[0], DOCUMENTS), 0)
        self.assertEqual(m.score("lent lent", DOCUMENTS[1], DOCUMENTS), m.score("lent", DOCUMENTS[1], DOCUMENTS))
