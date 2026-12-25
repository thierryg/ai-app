import os
import sys
import unittest

sys.path.insert(0, os.environ["SOLUTION"])
from saison import anormale, case, ecart, repere  # noqa: E402

S, H = 7 * 86400, 3600
LUNDI, DIMANCHE = 11 * H, 6 * 86400 + 3 * H                        # Lundi 11 h, et dimanche 3 h : l'heure de la sauvegarde.
PASSE = [(s * S + LUNDI + 60, v) for s, v in enumerate((100, 104, 98, 480))] + [(s * S + DIMANCHE, v) for s, v in enumerate((500, 510, 490, 505))]


class Saison(unittest.TestCase):
    def test_case(self):
        self.assertEqual([case(0), case(3599), case(3600), case(S - 1), case(S + LUNDI)], [0, 0, 1, 167, 11])

    def test_la_mediane_resiste(self):
        centre, habituel = repere(PASSE, 4 * S + LUNDI)
        self.assertEqual(centre, 102)
        self.assertAlmostEqual(habituel, 5.1)                      # 1,4826 x 3 vaut 4,4 : le plancher de 5 % prend le relais.

    def test_la_sauvegarde_est_normale(self):
        self.assertFalse(anormale(PASSE, 4 * S + DIMANCHE, 520))
        self.assertTrue(anormale(PASSE, 4 * S + LUNDI, 520))       # La même valeur, un autre jour.

    def test_trop_bas_aussi(self):
        self.assertLess(ecart(PASSE, 4 * S + DIMANCHE, 5), -6)
        self.assertTrue(anormale(PASSE, 4 * S + DIMANCHE, 5))      # La sauvegarde n'a pas tourné.

    def test_on_ne_sait_pas(self):
        self.assertIsNone(ecart(PASSE, 4 * S + LUNDI + H, 100))
        self.assertFalse(anormale(PASSE, 4 * S + LUNDI + H, 9999))

    def test_le_present_n_est_pas_le_passe(self):
        en_cours = [(4 * S + LUNDI + i, 520) for i in range(10)]
        self.assertTrue(anormale(PASSE + en_cours, 4 * S + LUNDI + 60, 520))

    def test_serie_plate(self):
        plate = [(s * S, 100) for s in range(4)]
        self.assertFalse(anormale(plate, 4 * S, 101))
