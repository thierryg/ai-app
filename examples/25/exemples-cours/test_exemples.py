import importlib
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).parent))
boucle, ordre, sondes, echelle, reprise, essai = (importlib.import_module(n) for n in ("01_boucle", "02_ordonnanceur", "03_sondes", "04_echelle", "05_reprise", "06_essai"))


class Exemples(unittest.TestCase):
    def test_boucle(self):
        self.assertEqual(set(boucle.vivre(True)), {3})
        self.assertIn(0, boucle.vivre(False))

    def test_ordonnanceur(self):
        r = {n: (noeud, raison) for n, noeud, raison in ordre.placer(ordre.PODS, ordre.NOEUDS)}
        self.assertEqual(r["modele-1"][0], "carte")
        self.assertIsNone(r["modele-2"][0])
        self.assertIn("gpu", r["modele-2"][1])
        self.assertIn("non tolérée", r["calcul"][1])

    def test_sondes(self):
        self.assertEqual(sondes.vivre(False, 600), (0, 600))
        morts, arret = sondes.vivre(True, 600)
        self.assertGreater(morts, 2)
        self.assertGreater(arret, 600)

    def test_echelle(self):
        self.assertEqual([echelle.copies_voulues(3, m, 60) for m in (90, 63, 20)], [5, 3, 1])
        rapide, lent, avance = (echelle.simuler(*a)[0] for a in ((2, 2), (120, 2), (120, 5)))
        self.assertLess(rapide, avance)
        self.assertLess(avance, lent)

    def test_reprise(self):
        self.assertAlmostEqual(reprise.parallele(0.99, 2), 0.9999)
        self.assertLess(reprise.serie(1, 0.999, 1), 0.9991)
        self.assertEqual(reprise.perte([1, 2, 3, 4], [2], 3), [3])
        self.assertEqual(reprise.perte([1, 2], [], 3), [1, 2], "aucune sauvegarde : tout est perdu")

    def test_essai(self):
        self.assertEqual([essai.verdict(*x) for x in ((0, 20), (0, 100), (9, 300))], ["attendre", "continuer", "retirer"])
        self.assertAlmostEqual(essai.au_plus(1, 2, 0.5), 0.75)


if __name__ == "__main__":
    unittest.main()
