import importlib
import os
import unittest

m = importlib.import_module(os.environ.get("MODULE", "corrige"))


class UnBudget(unittest.TestCase):
    def test_reservation(self):
        b = m.Budget(100)
        b.reserver(60)
        with self.assertRaises(m.Depassement):
            b.reserver(60)

    def test_la_reserve_est_rendue(self):
        b = m.Budget(100)
        b.regler(b.reserver(90), 20)
        b.regler(b.reserver(80), 80)
        self.assertEqual((b.depense, b.reserve), (100, 0))

    def test_alertes(self):
        b = m.Budget(100)
        self.assertEqual([b.regler(b.reserver(20), 20) for _ in range(5)], [[], [], [0.5], [0.8], []])

    def test_plafond_tenu(self):
        for simultanees in (1, 10, 50):
            self.assertLessEqual(m.observer(1000, simultanees, 100, 30, True), 1000)


if __name__ == "__main__":
    unittest.main()
