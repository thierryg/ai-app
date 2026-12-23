import csv
import unittest

import analyser
import journal


class Incident(unittest.TestCase):
    def test_journal_reproductible(self):
        with open(analyser.JOURNAL, encoding="utf-8") as fichier:
            lues = list(csv.reader(fichier))[1:]
        self.assertEqual(lues, [[str(v) for v in ligne] for ligne in journal.lignes()])

    def test_ce_que_dit_le_cours(self):
        avant, apres = analyser.bilan(1, 5), analyser.bilan(6, 10)
        self.assertAlmostEqual(apres["total"]["cout"] / avant["total"]["cout"], 2, delta=0.15)
        self.assertLess(apres["total"]["requetes"] / avant["total"]["requetes"], 1.03)
        self.assertEqual((round(avant["support"]["cache"], 2), apres["support"]["cache"]), (0.92, 0))


if __name__ == "__main__":
    unittest.main()
