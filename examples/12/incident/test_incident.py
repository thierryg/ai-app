import unittest

import analyser


class Incident(unittest.TestCase):
    def test_constats(self):
        releve = analyser.lire()
        dehors = {r["question"]: r for r in releve if not r["dans_le_corpus"]}
        self.assertEqual((len(releve), len(dehors)), (30, 14))
        self.assertLessEqual(set(analyser.INVENTEES), set(dehors))
        self.assertIn("104 jours", dehors["Combien de jours de congés payés a-t-on par an ?"]["libre"])
        self.assertNotIn("complet", {r["verdict"] for r in dehors.values()})        # Le verdict, lui, n'a jamais dit « complet ».

    def test_aucun_seuil_ne_separe(self):
        self.assertTrue(all(perdues or passees for perdues, passees in analyser.seuils(analyser.lire()).values()))


if __name__ == "__main__":
    unittest.main()
