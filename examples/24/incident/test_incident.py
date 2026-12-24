import datetime
import pathlib
import sys
import unittest

ICI = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(ICI))
import chercher  # noqa: E402


class Incident(unittest.TestCase):
    def test_trois_ecarts_de_forme(self):
        ecarts = chercher.controler.controler(ICI, datetime.date(2026, 12, 25))[0]
        self.assertEqual([n for n, _ in ecarts], ["Assistant des salariés", "R2", "R3"])

    def test_le_controle_humain_est_un_tampon(self):
        self.assertEqual(chercher.controle_humain(ICI / "decisions.csv"), (120, 3, 0))


if __name__ == "__main__":
    unittest.main()
