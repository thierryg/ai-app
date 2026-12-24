import pathlib
import sys
import unittest

ICI = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(ICI))
import analyser  # noqa: E402


class Enquete(unittest.TestCase):
    def setUp(self):
        self.lignes = analyser.missions(ICI / "signaux.jsonl")
        self.i = analyser.bascule(self.lignes)
        self.m = analyser.comparer(self.lignes, self.i)

    def test_le_moment(self):
        self.assertEqual((len(self.lignes), self.i), (24, 12))

    def test_les_fausses_pistes(self):
        self.assertEqual(self.m["spans en erreur"], (0, 0))
        for nom in ("jetons d'entrée, par appel", "appels au modèle"):
            avant, apres = self.m[nom]
            self.assertLess(abs(apres / avant - 1), 0.2, nom)

    def test_la_cause(self):
        avant, apres = self.m["attente du premier mot (s)"]
        self.assertGreater(apres / avant, 4)
        avant, apres = self.m["part servie par le cache (%)"]
        self.assertGreater(avant, 90)
        self.assertLess(apres, 40)


if __name__ == "__main__":
    unittest.main()
