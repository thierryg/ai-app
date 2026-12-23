import importlib
import os
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).parent))
module = importlib.import_module(os.environ.get("MODULE", "corrige"))
QUOTA = (429, {"retry-after": "2"}, {"code": "rate_limit_exceeded"})
BON = (200, {}, {"texte": "oui"})


class Tests(unittest.TestCase):
    def lancer(self, *reponses, budget=60, hasard=0.5):
        self.attentes, suite = [], iter(reponses)
        self.restantes = suite
        return module.appeler(lambda: next(suite), self.attentes.append, lambda: hasard, budget)

    def test_attend_ce_que_demande_le_serveur(self):
        self.assertEqual(self.lancer(QUOTA, BON), {"texte": "oui"})
        self.assertGreaterEqual(self.attentes[0], 2)

    def test_le_hasard_s_ajoute_et_double(self):
        self.lancer((503, {}, {}), (503, {}, {}), BON)
        self.assertEqual(self.attentes, [0.5, 1.0])

    def test_n_insiste_pas_sur_une_requete_fausse(self):
        with self.assertRaises(module.Abandon):
            self.lancer((400, {}, {}), BON)
        self.assertEqual(next(self.restantes), BON)

    def test_n_insiste_pas_sur_un_plafond_de_depenses(self):
        for refus in ((429, {}, {"code": "insufficient_quota"}), (429, {}, {"code": "enforced_spend_limit_reached"}),
                      (429, {"x-should-retry": "false", "retry-after": "1"}, {})):
            with self.assertRaises(module.Abandon):
                self.lancer(refus, BON)
            self.assertEqual((next(self.restantes), self.attentes), (BON, []))

    def test_respecte_le_budget_de_temps(self):
        with self.assertRaises(module.Abandon):
            self.lancer(*[QUOTA] * 5, BON, budget=5)
        self.assertLessEqual(sum(self.attentes), 5)
