import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import service


class Incident(unittest.TestCase):
    def setUp(self):
        self.fournisseur = service.Fournisseur()
        self.fournisseur.modeles["assistant-4"] = "retiré"

    def test_la_version_en_panne_accuse_la_charge(self):
        self.assertIn("surchargé", service.repondre_en_panne(self.fournisseur, "?"))
        self.assertEqual(self.fournisseur.appels, ["assistant-4"] * 3)

    def test_la_version_corrigee_se_replie_et_alerte(self):
        journal = []
        self.assertIn("[assistant-5]", service.repondre_corrige(self.fournisseur, "?", journal=journal.append))
        self.assertEqual(self.fournisseur.appels, ["assistant-4", "assistant-5"])
        self.assertIn("assistant-4", journal[0])

    def test_une_autre_erreur_n_est_pas_masquee(self):
        def refuser(modele, question):
            raise service.Erreur(401, "authentication_error")
        self.fournisseur.completer = refuser
        with self.assertRaises(service.Erreur):
            service.repondre_corrige(self.fournisseur, "?", journal=lambda _: None)

    def test_controle_preventif(self):
        self.assertEqual(service.controle_du_matin(self.fournisseur, ["assistant-4", "assistant-5"]), ["assistant-4"])


if __name__ == "__main__":
    unittest.main()
