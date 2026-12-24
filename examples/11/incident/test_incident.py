import unittest

import analyser


class Incident(unittest.TestCase):
    def test_deux_defauts_distincts(self):
        g = analyser.groupes(analyser.lire())
        self.assertEqual([len(l) for l in g.values()], [20, 40])
        for lignes in g.values():
            self.assertLess(analyser.bilan(lignes)[1], 0.9)     # L'index perd des voisins partout.
        comptes, _ = analyser.bilan(g["références"])
        self.assertEqual(comptes["ancien"], (20, 20))           # Les mots suffisent aux références…
        self.assertLess(comptes["exact"][0], 20)                # … que le modèle seul confond, même sans index approché.


if __name__ == "__main__":
    unittest.main()
