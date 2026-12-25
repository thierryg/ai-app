import os
import sys
import unittest

sys.path.insert(0, os.environ["SOLUTION"])
from comparer import comparer  # noqa: E402


def e(couts, donnees="c1bd", sur="validation"):
    return {"nom": "x", "donnees": donnees, "seuil_choisi_sur": sur, "couts": couts}


class Comparer(unittest.TestCase):
    def test_nettement_meilleur(self):
        self.assertEqual(comparer(e([300, 310, 305]), e([200, 205, 210])), "b")
        self.assertEqual(comparer(e([200, 205, 210]), e([300, 310, 305])), "a")

    def test_la_chance_n_est_pas_un_progres(self):
        self.assertEqual(comparer(e([300, 310, 305]), e([280, 330, 298])), "égalité")
        self.assertEqual(comparer(e([300, 300, 300]), e([300, 300, 300])), "égalité")

    def test_autres_donnees(self):
        self.assertEqual(comparer(e([300, 310, 305]), e([100, 101, 102], donnees="f115")), "incomparable")

    def test_seuil_choisi_sur_le_test(self):
        self.assertEqual(comparer(e([300, 310, 305]), e([100, 101, 102], sur="test")), "incomparable")

    def test_une_seule_graine(self):
        self.assertEqual(comparer(e([300]), e([100])), "incomparable")
