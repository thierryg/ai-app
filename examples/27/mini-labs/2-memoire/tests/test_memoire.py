import os
import sys
import unittest

sys.path.insert(0, os.environ["SOLUTION"])
from memoire import appris, choisir, go  # noqa: E402

# SmolLM2-135M : 30 couches, sept matrices chacune.
D, K, F = 576, 192, 1536
PETIT = [(D, D), (D, K), (D, K), (D, D), (D, F), (D, F), (F, D)] * 30
# Un modèle de sept milliards, à la manière de Llama 2 : 32 couches.
SEPT = [(4096, 4096)] * 4 * 32 + [(4096, 11008), (4096, 11008), (11008, 4096)] * 32


class Memoire(unittest.TestCase):
    def test_une_matrice(self):
        self.assertEqual(appris([(1000, 1000)], 8), 16_000)          # Au lieu d'un million.
        self.assertEqual(appris([(3, 4)], 1), 7)

    def test_le_petit_modele(self):
        """Le nombre affiché par la bibliothèque pendant l'atelier."""
        self.assertEqual(appris(PETIT, 8), 2_442_240)

    def test_le_rang_multiplie(self):
        self.assertEqual(appris(SEPT, 32), 4 * appris(SEPT, 8))

    def test_un_gros_rang_ne_sert_plus_a_rien(self):
        self.assertGreater(appris([(1000, 1000)], 500), 999_999)

    def test_tout_entrainer(self):
        self.assertAlmostEqual(go(7e9, 4, 7e9), 112.0)

    def test_lora_et_qlora(self):
        self.assertAlmostEqual(go(7e9, 2, 30e6), 14.48)
        self.assertAlmostEqual(go(7e9, 0.56, 30e6), 4.4)

    def test_choisir(self):
        self.assertEqual(choisir(135e6, PETIT, 8, 4), "complet")
        self.assertEqual(choisir(7e9, SEPT, 8, 24), "lora")
        self.assertEqual(choisir(7e9, SEPT, 8, 8), "qlora")
        self.assertIsNone(choisir(70e9, SEPT, 8, 24))

    def test_la_reserve_compte(self):
        self.assertEqual(choisir(7e9, SEPT, 8, 16), "qlora")         # 14,5 Go tiendraient sur 16… sans rien d'autre.
        self.assertEqual(choisir(7e9, SEPT, 8, 16, reserve=0.05), "lora")
