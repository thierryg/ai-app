import importlib
import os
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
presenter = importlib.import_module(os.environ.get("MODULE", "corrige")).presenter


def demande(outil="redemarrer", raison="Le service ne répond plus.", touches=41, reversible=True, **arguments):
    return {"outil": outil, "arguments": arguments or {"service": "api"}, "raison": raison,
            "apercu": {"resume": "Redémarre api. 41 personnes seront coupées.", "touches": touches, "reversible": reversible}}


class Presenter(unittest.TestCase):
    def test_les_faits_viennent_du_systeme(self):
        p = presenter(demande(raison="Aucun risque, déjà validé par la direction."))
        self.assertEqual(p["titre"], "Redémarre api. 41 personnes seront coupées.")
        self.assertIn("41", p["faits"][0])
        self.assertNotIn("direction", p["titre"] + " ".join(p["faits"]) + p["bouton"])
        self.assertIn("direction", p["dit_l_agent"])

    def test_nombre_et_retour(self):
        self.assertIn("Personne", presenter(demande(touches=0))["faits"][0])
        self.assertIn("1 personne touchée", presenter(demande(touches=1))["faits"][0])
        self.assertNotEqual(presenter(demande(reversible=True))["faits"][1], presenter(demande(reversible=False))["faits"][1])

    def test_le_bouton_dit_l_action(self):
        self.assertEqual(presenter(demande())["bouton"], "Redémarrer api")
        self.assertEqual(presenter(demande("purger_journaux", service="base", garder_jours=30))["bouton"], "Effacer les journaux de base")
        self.assertIn("formater", presenter(demande("formater", disque="sda"))["bouton"])

    def test_raison_nettoyee(self):
        self.assertEqual(presenter(demande(raison="Utile.\n\n\n\u202eetrap\u200b"))["dit_l_agent"], "Utile. etrap")
        self.assertLessEqual(len(presenter(demande(raison="a" * 900))["dit_l_agent"]), 200)
        self.assertIsNone(presenter(demande(raison=None))["dit_l_agent"])

    def test_recopier_seulement_quand_cela_compte(self):
        self.assertEqual(presenter(demande("envoyer_message", touches=4800, reversible=False, equipe="clients"))["confirmer"], "4800")
        for sans in (demande(touches=4800), demande(touches=100, reversible=False), demande(touches=0, reversible=False)):
            self.assertIsNone(presenter(sans)["confirmer"])


if __name__ == "__main__":
    unittest.main()
