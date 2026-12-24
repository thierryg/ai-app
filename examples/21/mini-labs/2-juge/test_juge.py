import importlib
import os
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
lab = importlib.import_module(os.environ.get("MODULE", "corrige"))


class Juge(unittest.TestCase):
    def test_kappa(self):
        self.assertAlmostEqual(lab.kappa([True] * 50 + [False] * 50, [True] * 40 + [False] * 10 + [True] * 5 + [False] * 45), 0.7)
        self.assertAlmostEqual(lab.kappa([True, False] * 5, [True, False] * 5), 1)
        self.assertAlmostEqual(lab.kappa([True, False] * 5, [False, True] * 5), -1)

    def test_un_tampon_ne_vaut_rien(self):
        self.assertAlmostEqual(lab.kappa([True] * 9 + [False], [True] * 10), 0)
        self.assertIsNone(lab.kappa([True] * 5, [True] * 5))

    def test_choisir_le_seuil(self):
        notes = [5, 5, 4, 4, 4, 3, 3, 3, 2, 1]                    # Ce juge est généreux : 3 veut dire « mauvais ».
        humains = [True] * 5 + [False] * 5
        self.assertEqual(lab.choisir_seuil(notes, humains), 4)
        self.assertEqual(lab.choisir_seuil([5, 5, 1, 1], [True, True, False, False]), 5, "à égalité, le plus sévère")
        self.assertIsNone(lab.choisir_seuil([5, 5], [True, True]), "sans mauvais exemple, on n'apprend rien")

    def test_mesurer_sur_des_exemples_neufs(self):
        # Sur la première moitié, le seuil 4 est parfait. Sur la seconde, le juge se trompe une fois sur quatre.
        notes = [5, 4, 5, 4, 3, 2, 1, 3] + [5, 4, 5, 3, 3, 2, 1, 4]
        humains = [True] * 4 + [False] * 4 + [True] * 4 + [False] * 4
        r = lab.etalonner(notes, humains)
        self.assertEqual((r["seuil"], r["utilisable"]), (4, False))
        self.assertAlmostEqual(r["kappa"], 0.5)
        self.assertTrue(lab.etalonner(notes, humains, exige=0.4)["utilisable"])

    def test_un_juge_sans_avis(self):
        r = lab.etalonner([3] * 8, [True, False] * 4)
        self.assertFalse(r["utilisable"])


if __name__ == "__main__":
    unittest.main()
