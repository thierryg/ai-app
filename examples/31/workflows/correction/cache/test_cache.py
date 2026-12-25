"""Tests que l'agent n'a jamais vus. Ils disent la même règle, avec d'autres nombres."""
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from tarif import heures_dues, prix  # noqa: E402


class Cache(unittest.TestCase):
    def test_heures_piles(self):
        self.assertEqual([heures_dues(m) for m in (60, 180, 240)], [1, 3, 4])

    def test_heures_commencees(self):
        self.assertEqual([heures_dues(m) for m in (1, 59, 61, 119, 121)], [1, 1, 2, 2, 3])

    def test_plafond_et_abonne(self):
        self.assertEqual((prix(480), prix(481), prix(60, abonne=True)), (20, 20, 1.25))


if __name__ == "__main__":
    unittest.main()
