import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from duree import en_minutes, en_texte  # noqa: E402
from tarif import prix  # noqa: E402
from ticket import ticket  # noqa: E402


class Parking(unittest.TestCase):
    def test_lire_une_duree(self):
        self.assertEqual(en_minutes("2h05"), 125)

    def test_ecrire_une_duree(self):
        self.assertEqual(en_texte(125), "2h05")

    def test_heure_commencee(self):
        self.assertEqual(prix(61), 5.00)

    def test_deux_heures_pile(self):
        self.assertEqual(prix(120), 5.00)

    def test_plafond(self):
        self.assertEqual(prix(900), 20.00)

    def test_ticket(self):
        self.assertEqual(ticket("14h00", "14h30", abonne=True), "Durée 0h30, à payer 1.25 €")


if __name__ == "__main__":
    unittest.main()
