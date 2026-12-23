import importlib
import os
import unittest

m = importlib.import_module(os.environ.get("MODULE", "corrige"))


class Cout(unittest.TestCase):
    def test_un_tour(self):
        """2 050 jetons lus à 2 $, 200 écrits à 10 $ : 6 100 microdollars."""
        self.assertAlmostEqual(m.conversation(m.TARIF, 1, 2000, 50, 200)[0], 6100)

    def test_historique(self):
        self.assertAlmostEqual(m.conversation(m.TARIF, 2, 2000, 50, 200)[1], (2050 + 250) * 2 + 2000)

    def test_cache(self):
        premier, second = m.conversation(m.TARIF, 2, 2000, 50, 200, cache=True)
        self.assertAlmostEqual(premier, 2050 * 2.5 + 2000)
        self.assertAlmostEqual(second, 2050 * 0.1 + 250 * 2.5 + 2000)

    def test_le_premier_tour_coute_plus_avec_un_cache(self):
        sans, avec = (m.conversation(m.TARIF, 20, 2000, 50, 200, c) for c in (False, True))
        self.assertGreater(avec[0], sans[0])
        self.assertLess(sum(avec), sum(sans) / 2)


if __name__ == "__main__":
    unittest.main()
