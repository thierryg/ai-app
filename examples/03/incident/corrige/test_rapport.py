import unittest

import rapport


class Rapport(unittest.TestCase):
    def test_jour(self):
        self.assertEqual(rapport.jour(1782858600), "2026-07-01")

    def test_entete(self):
        self.assertEqual(rapport.entete("plateforme"), "Rapport de plateforme")

    def test_total(self):
        self.assertEqual(rapport.total([{"jetons": 100}, {"jetons": 200}]), 300)  # Les données sont dans le test.


if __name__ == "__main__":
    unittest.main()
