import importlib
import os
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).parent))
classer = importlib.import_module(os.environ.get("MODULE", "corrige")).classer


def faits(texte=False, construire=False, seul=False):
    return {"produit_du_texte": texte, "sert_a_construire": construire, "agit_seul": seul}


class Couches(unittest.TestCase):
    def test_api_de_modele(self):
        self.assertEqual(classer(faits(texte=True)), {"fournisseur"})

    def test_framework(self):
        self.assertEqual(classer(faits(construire=True)), {"plateforme"})

    def test_agent_de_code(self):
        self.assertEqual(classer(faits(seul=True)), {"agent"})

    def test_serveur_d_inference(self):
        # Il exécute les modèles des autres : ni éditeur du modèle, ni plateforme, ni agent.
        self.assertEqual(classer(faits()), {"infrastructure"})

    def test_agent_que_l_on_peut_aussi_programmer(self):
        self.assertEqual(classer(faits(construire=True, seul=True)), {"plateforme", "agent"})

    def test_editeur_present_partout(self):
        self.assertEqual(classer(faits(True, True, True)), {"fournisseur", "plateforme", "agent"})


if __name__ == "__main__":
    unittest.main()
