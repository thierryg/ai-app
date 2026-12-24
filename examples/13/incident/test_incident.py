import unittest

import analyser


class Incident(unittest.TestCase):
    def setUp(self):
        self.resolues = [m for m in analyser.lire() if m["etat"] == "resolu"]

    def test_deux_succes_a_tort(self):
        self.assertEqual(sum(m["etat_reel"] == "en panne" for m in self.resolues), 2)

    def test_la_regle_separe(self):
        for m in self.resolues:
            self.assertEqual(bool(analyser.non_verifies(m)), m["etat_reel"] == "en panne", m["demande"])

    def test_une_preuve_oubliee_coute_deux_refus(self):
        self.assertEqual(sum(bool(analyser.non_verifies(m, liste_admise=False)) for m in self.resolues), 4)


if __name__ == "__main__":
    unittest.main()
