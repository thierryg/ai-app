import importlib
import os
import pathlib
import random
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
lab = importlib.import_module(os.environ.get("MODULE", "corrige"))


def releves(n, gagnes, perdus, bons=None):
    """n cas : « perdus » passent de 1 à 0, « gagnes » de 0 à 1, les autres ne changent pas."""
    stables = n - gagnes - perdus
    bons = stables if bons is None else bons
    fixes = [1] * bons + [0] * (stables - bons)
    return [1] * perdus + [0] * gagnes + fixes, [0] * perdus + [1] * gagnes + fixes


class Intervalle(unittest.TestCase):
    def test_a_la_main(self):
        # 40 cas, 6 gagnés, 2 perdus : écart 0,1 ; somme des carrés 8 - 40 × 0,01 = 7,6 ; erreur type 0,0689.
        for obtenu, attendu in zip(lab.intervalle(*releves(40, 6, 2)), (0.1, -0.0351, 0.2351)):
            self.assertAlmostEqual(obtenu, attendu, places=4)

    def test_les_cas_stables_ne_comptent_pas_dans_l_ecart_type(self):
        self.assertEqual(lab.intervalle(*releves(40, 6, 2, bons=32)), lab.intervalle(*releves(40, 6, 2, bons=0)))

    def test_decision(self):
        for attendu, n, gagnes, perdus in (("meilleur", 100, 20, 5), ("pire", 100, 5, 20), ("on ne sait pas", 54, 4, 6), ("pas pire", 400, 6, 6), ("pas pire", 54, 5, 1)):
            with self.subTest(attendu=attendu, n=n):
                self.assertEqual(lab.decision(*releves(n, gagnes, perdus)), attendu)

    def test_combien_de_cas(self):
        self.assertEqual([lab.cas_utiles(e, 0.2) for e in (0.10, 0.05, 0.02)], [149, 620, 3913])

    def test_la_promesse_est_tenue(self):
        """Avec ce nombre de cas, un vrai progrès de 10 points est vu environ huit fois sur dix."""
        alea, vus, n = random.Random(21), 0, lab.cas_utiles(0.10, 0.20)
        for _ in range(400):
            tirage = [alea.random() for _ in range(n)]
            avant = [int(t < 0.05) for t in tirage]                          # 5 % perdus, 15 % gagnés.
            apres = [int(0.05 <= t < 0.20) for t in tirage]
            vus += lab.intervalle(avant, apres)[1] > 0
        self.assertTrue(0.74 < vus / 400 < 0.88, vus / 400)


if __name__ == "__main__":
    unittest.main()
