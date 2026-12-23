"""Compare vos calculs à un calcul de référence."""
import importlib
import math
import os
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).parent))
copie = importlib.import_module(os.environ.get("MODULE", "corrige"))
Q, K, V = (0, 1), [(1, 0), (1, 1), (0, 1)], [(2, 0), (0, 2), (4, 4)]


def reference(visibles):
    e = [math.exp((Q[0] * k[0] + Q[1] * k[1]) / math.sqrt(2)) if i < visibles else 0 for i, k in enumerate(K)]
    poids = [x / sum(e) for x in e]
    return poids, [sum(p * v[c] for p, v in zip(poids, V)) for c in (0, 1)]


class Papier(unittest.TestCase):
    def comparer(self, obtenu, attendu, etape):
        for a, b in zip(obtenu, attendu, strict=True):
            self.assertAlmostEqual(a, b, delta=0.011, msg=etape)

    def test_sans_masque(self):
        poids, sortie = reference(3)
        self.comparer(copie.POIDS, poids, "poids sans masque")
        self.comparer(copie.SORTIE, sortie, "sortie sans masque")

    def test_avec_masque(self):
        poids, sortie = reference(2)
        self.comparer(copie.POIDS_MASQUES, poids, "poids avec masque")
        self.comparer(copie.SORTIE_MASQUEE, sortie, "sortie avec masque")


if __name__ == "__main__":
    unittest.main()
