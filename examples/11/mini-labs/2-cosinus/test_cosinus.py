import importlib
import math
import os
import unittest

m = importlib.import_module(os.environ.get("MODULE", "corrige"))
TEXTES = {"note courte": [0.4, 0.2], "long rapport": [3, 6], "page moyenne": [2, 0.2]}
ORDRE = ["note courte", "page moyenne", "long rapport"]


class Cosinus(unittest.TestCase):
    def test_la_longueur_ne_compte_pas(self):
        self.assertEqual(m.classer([2, 1], TEXTES), ORDRE)
        self.assertEqual(m.classer([200, 100], TEXTES), ORDRE)

    def test_preparer_rend_le_produit_suffisant(self):
        prets = m.preparer(TEXTES)
        self.assertEqual(sorted(prets, key=lambda n: -math.sumprod([2, 1], prets[n])), ORDRE)
        for v in prets.values():
            self.assertAlmostEqual(math.hypot(*v), 1)
