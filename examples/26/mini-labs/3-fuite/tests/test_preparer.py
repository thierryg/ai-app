import copy
import os
import random
import sys
import unittest

sys.path.insert(0, os.environ["SOLUTION"])
from preparer import preparer  # noqa: E402

ALEA = random.Random(3)
LIGNES = [{"jour": j, "disque": f"d{d}", "utilise": ALEA.uniform(20, 95), "ecrit": ALEA.uniform(0, 3), "tickets_ouverts_apres": ALEA.randint(0, 2), "sature": ALEA.random() < 0.1}
          for d in range(10) for j in range(100)]


class Preparer(unittest.TestCase):
    def setUp(self):
        self.avant, self.apres = preparer(copy.deepcopy(LIGNES))

    def test_le_passe_puis_le_futur(self):
        self.assertLess(max(e["jour"] for e in self.avant), min(e["jour"] for e in self.apres))

    def test_un_trou_de_la_longueur_de_la_question(self):
        self.assertGreater(min(e["jour"] for e in self.apres) - max(e["jour"] for e in self.avant), 7)

    def test_rien_du_futur_dans_les_variables(self):
        """On change les tickets, qui arrivent après : les variables ne doivent pas bouger."""
        autres = [{**l, "tickets_ouverts_apres": 9} for l in LIGNES]
        self.assertEqual([e["x"] for e in preparer(autres)[0]], [e["x"] for e in self.avant])

    def test_le_test_n_influence_pas_l_entrainement(self):
        """On change les valeurs du jeu de test : l'entraînement ne doit pas bouger d'un chiffre."""
        premier = min(e["jour"] for e in self.apres)
        autres = [{**l, "utilise": 0.0} if l["jour"] >= premier else l for l in copy.deepcopy(LIGNES)]
        self.assertEqual(preparer(autres)[0], self.avant)

    def test_il_reste_assez_de_donnees(self):
        self.assertGreater(len(self.avant), 600)
        self.assertGreater(len(self.apres), 150)
        self.assertIn("utilise", self.avant[0]["x"])
