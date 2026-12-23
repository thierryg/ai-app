import unittest

import analyser


class Incident(unittest.TestCase):
    def test_huit_rapports_complets(self):
        for n in range(4):
            for actives in analyser.itertools.combinations(analyser.RETOUCHES, n):
                self.assertEqual(analyser.rapport(actives)["total"], 60)

    def test_responsable(self):
        annulations = analyser.annuler_une_a_une()
        self.assertEqual(max(annulations, key=lambda r: len(annulations[r]["gagnes"])), "exemples")
        self.assertEqual(annulations["exemples"]["decision"], "accepter")
        self.assertTrue(all(e < 0 for e in analyser.effet_moyen("exemples")[1]))


if __name__ == "__main__":
    unittest.main()
