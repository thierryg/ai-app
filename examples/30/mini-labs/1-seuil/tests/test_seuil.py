import os
import sys
import unittest

sys.path.insert(0, os.environ["SOLUTION"])
from seuil import choisir, compter, precision, rappel  # noqa: E402

JOUR = [(40, False), (60, False), (130, True), (120, False), (200, False), (190, False), (560, True), (90, False)]


class Seuil(unittest.TestCase):
    def test_compter(self):
        self.assertEqual(compter(JOUR, 150), {"vues": 1, "manquees": 1, "fausses": 2, "calmes": 4})

    def test_le_seuil_lui_meme_n_est_pas_une_alerte(self):
        self.assertEqual(compter([(150, False)], 150)["fausses"], 0)

    def test_precision_et_rappel(self):
        c = compter(JOUR, 150)
        self.assertEqual((precision(c), rappel(c)), (1 / 3, 1 / 2))

    def test_silence(self):
        self.assertIsNone(precision(compter(JOUR, 1000)))
        self.assertIsNone(rappel(compter([(1, False)], 0)))

    def test_choisir(self):
        self.assertEqual(choisir(JOUR, 0), 200)                    # Une panne vue, aucune fausse alerte.
        self.assertEqual(choisir(JOUR, 2), 120)                    # Les deux, au prix de deux fausses alertes.
        self.assertEqual(choisir(JOUR, 1), 200)                    # Une fausse alerte de plus n'achète rien.

    def test_aucun_bon_seuil(self):
        self.assertIsNone(choisir([(10, True), (50, False), (60, False)], 1))
