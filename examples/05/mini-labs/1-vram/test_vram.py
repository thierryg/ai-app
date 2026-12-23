"""Compare votre estimation aux mesures faites sur une RTX A500, avec llama.cpp."""
import importlib
import os
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).parent))
copie = importlib.import_module(os.environ.get("MODULE", "corrige"))


class Vram(unittest.TestCase):
    def test_poids(self):
        for bits, taille in ((16.0046, 3706.38), (8.5068, 1970.02), (5.4030, 1251.24), (4.1066, 951.03)):
            self.assertAlmostEqual(copie.poids(1.9426e9, bits) / taille, 1, delta=0.01)

    def test_cache(self):
        self.assertEqual(copie.cache(6, 2, 256, 4096), 48)
        self.assertEqual(copie.cache(6, 2, 256, 2048, places=8), 192)
        self.assertEqual(copie.cache(6, 2, 256, 4096, octets=1), 24)

    def test_a_moins_de_15_pour_cent_de_la_mesure(self):
        for jetons, mesure in ((4096, 1448), (32768, 1812), (131072, 3060)):
            estime = copie.poids(1.9426e9, 5.403) + copie.cache(6, 2, 256, jetons)
            self.assertLess(abs(estime - mesure) / mesure, 0.15, jetons)


if __name__ == "__main__":
    unittest.main()
