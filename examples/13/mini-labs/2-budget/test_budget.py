import importlib
import os
import unittest

module = importlib.import_module(os.environ.get("MODULE", "corrige"))


class Budget(unittest.TestCase):
    def test_tours(self):
        b = module.Budget(2, 10_000)
        for _ in range(2):
            self.assertEqual(b.reserver(100, 500), 500)
            b.payer(100, 20)
        self.assertRaises(module.Epuise, b.reserver, 100, 500)

    def test_la_reponse_est_raccourcie(self):
        self.assertEqual(module.Budget(5, 1000).reserver(800, 500), 200)

    def test_refus_avant_la_depense(self):
        b = module.Budget(5, 1000)
        self.assertRaises(module.Epuise, b.reserver, 960, 500)
        self.assertEqual((b.tours, b.jetons), (5, 1000))        # Rien n'a été consommé.

    def test_le_contexte_grandit(self):
        """Chaque tour relit tout. À 300 jetons de plus par tour, 5 000 jetons ne paient pas 16 tours, mais 5."""
        b, faits = module.Budget(100, 5000), 0
        with self.assertRaises(module.Epuise):
            while faits < 100:
                b.reserver(300 * (faits + 1), 100)
                b.payer(300 * (faits + 1), 50)
                faits += 1
        self.assertEqual(faits, 5)


if __name__ == "__main__":
    unittest.main()
