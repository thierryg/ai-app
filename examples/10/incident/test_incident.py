import unittest

import analyser
import fabriquer


class Incident(unittest.TestCase):
    def test_fichier_a_jour(self):
        self.assertEqual(analyser.lire(), fabriquer.fabriquer())

    def test_la_version_explique_tout_l_extracteur_rien(self):
        fragments = analyser.lire()
        chaine, extracteur = analyser.croiser(fragments, "chaine"), analyser.croiser(fragments, "extracteur")
        self.assertEqual(chaine["7"][0], 0)
        self.assertEqual(chaine["8"][0], chaine["8"][1])
        self.assertTrue(all(0 < n < total for n, total in extracteur.values()))
