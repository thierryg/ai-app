import importlib
import os
import unittest

m = importlib.import_module(os.environ.get("MODULE", "corrige"))


class Reranker(unittest.TestCase):
    def test_seule_la_tete_bouge(self):
        candidats = [{"id": i, "note": n} for i, n in zip("abcd", (0.1, 0.5, 0.3, 0.9))]
        self.assertEqual([c["id"] for c in m.reclasser(candidats, 3)], ["b", "c", "a", "d"])
        self.assertEqual([c["id"] for c in m.reclasser(candidats, 0)], ["a", "b", "c", "d"])

    def test_mesures(self):
        self.assertEqual(m.mesurer(0)[:2], (10, 14))
        self.assertEqual(m.mesurer(20)[:2], (15, 18))
        self.assertAlmostEqual(m.mesurer(0)[2], 0.59, places=2)
        self.assertAlmostEqual(m.mesurer(20)[2], 0.81, places=2)
