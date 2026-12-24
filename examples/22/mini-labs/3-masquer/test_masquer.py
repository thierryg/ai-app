import importlib
import os
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
masquer = importlib.import_module(os.environ.get("MODULE", "corrige")).masquer


class Masquer(unittest.TestCase):
    def test_1_ce_qui_doit_disparaitre(self):
        for texte, attendu in {"Écrire à lea.martin+vip@exemple.co.uk.": "Écrire à [courriel].", "Appelez le 06 12 34 56 78 !": "Appelez le [téléphone] !",
                               "tél. +33 612345678": "tél. [téléphone]", "carte 4111 1111 1111 1111": "carte [carte]",
                               "IBAN FR14 2004 1010 0505 0001 3M02 606": "IBAN [iban]", "clé sk-test_1234567890": "clé [secret]"}.items():
            with self.subTest(texte):
                self.assertEqual(masquer(texte), attendu)

    def test_2_ce_qui_doit_rester(self):
        """Une trace dont on a effacé les numéros ne sert plus à enquêter."""
        for texte in ("trace 4bf92f3577b34da6a3ce929d0e0e4736", "commande 1234567890123456", "le 24/12/2026 à 21:40:12", "10.214.4.176:4318",
                      "écran 1920 1080", "erreur au bloc 0612345678901", "@equipe-paie"):
            with self.subTest(texte):
                self.assertEqual(masquer(texte), texte)

    def test_3_en_profondeur(self):
        recu = {"service": "paie", "essais": 3, "clients": [{"courriel": "a@b.fr"}, "06.12.34.56.78"], "marche": True, "a@b.fr": 1}
        self.assertEqual(masquer(recu), {"service": "paie", "essais": 3, "clients": [{"courriel": "[courriel]"}, "[téléphone]"], "marche": True, "[courriel]": 1})

    def test_4_un_secret_sans_forme(self):
        self.assertEqual(masquer({"utilisateur": "lea", "Mot_de_passe": "azerty"}), {"utilisateur": "lea", "Mot_de_passe": "[secret]"})

    def test_5_l_original_ne_change_pas(self):
        recu = {"clients": ["a@b.fr"]}
        masquer(recu)
        self.assertEqual(recu, {"clients": ["a@b.fr"]}, "l'application a encore besoin de la vraie valeur")


if __name__ == "__main__":
    unittest.main()
