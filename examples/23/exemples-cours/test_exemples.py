"""Chaque exemple s'exécute, et affiche ce que le cours en dit."""
import pathlib
import subprocess
import sys
import unittest

ICI = pathlib.Path(__file__).resolve().parent
ATTENDU = {"01_filtre_de_mots": "2 attaques arrêtées sur 8", "02_trois_pouvoirs": "UNE PERSONNE DOIT DÉCIDER", "03_lien_qui_fuit": "relais de confiance    FUITE        FUITE        rien",
           "04_base_empoisonnee": "5.45  avis clients", "05_pour_le_compte_de": "par_attribut     Léa          refusé",
           "06_masquer_trop_tard": "en base64          FUITE                rien"}


class Exemples(unittest.TestCase):
    def test_sorties(self):
        for nom, extrait in ATTENDU.items():
            with self.subTest(nom):
                r = subprocess.run([sys.executable, str(ICI / f"{nom}.py")], text=True, capture_output=True)
                self.assertEqual(r.returncode, 0, r.stderr)
                self.assertIn(extrait, r.stdout)


if __name__ == "__main__":
    unittest.main()
