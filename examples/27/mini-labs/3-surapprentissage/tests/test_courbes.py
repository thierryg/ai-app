import os
import sys
import unittest

sys.path.insert(0, os.environ["SOLUTION"])
from courbes import diagnostic, meilleur_moment, suspecte  # noqa: E402

NAN = float("nan")


class Courbes(unittest.TestCase):
    def test_arret(self):
        self.assertEqual(meilleur_moment([1.0, 0.5, 0.3, 0.32, 0.35, 0.4]), 2)
        self.assertEqual(meilleur_moment([1.0, 0.5, 0.3, 0.2]), 3)
        self.assertEqual(meilleur_moment([0.3]), 0)

    def test_un_gain_minuscule_ne_compte_pas(self):
        self.assertEqual(meilleur_moment([1.0, 0.300, 0.299, 0.298, 0.1]), 1)

    def test_la_patience_laisse_une_chance(self):
        self.assertEqual(meilleur_moment([1.0, 0.5, 0.52, 0.3], patience=2), 3)
        self.assertEqual(meilleur_moment([1.0, 0.5, 0.52, 0.3], patience=1), 1)

    def test_des_petits_gains_s_additionnent(self):
        self.assertEqual(meilleur_moment([0.5, 0.494, 0.488, 0.482], patience=3), 2)

    def test_diagnostics(self):
        self.assertEqual(diagnostic([2.0, 1.5, 1.1], [2.1, 1.6, 1.2]), "sous-apprentissage")
        self.assertEqual(diagnostic([2.0, 0.5, 0.1, 0.01], [2.1, 0.6, 0.5, 0.8]), "surapprentissage")
        self.assertEqual(diagnostic([2.0, 0.5, 0.3, 0.295], [2.1, 0.6, 0.4, 0.4]), "bon")
        self.assertEqual(diagnostic([2.0, 3.0, 7.5], [2.1, 3.1, 8.0]), "instable")
        self.assertEqual(diagnostic([2.0, 0.5, NAN], [2.1, 0.6, NAN]), "instable")

    def test_trop_belle(self):
        """Les tournures de l'entraînement sont aussi dans la validation : les deux courbes tombent ensemble à zéro."""
        self.assertTrue(suspecte([2.0, 0.1, 0.012], [2.0, 0.1, 0.014]))
        self.assertFalse(suspecte([2.0, 0.1, 0.012], [2.0, 0.3, 0.149]))
        self.assertFalse(suspecte([2.0, 0.6, 0.5], [2.0, 0.6, 0.5]))
