import pathlib
import subprocess
import sys
import unittest

ICI = pathlib.Path(__file__).resolve().parent


class Exemples(unittest.TestCase):
    def attendu(self, nom, *extraits):
        r = subprocess.run([sys.executable, str(ICI / nom)], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        for e in extraits:
            self.assertIn(e, r.stdout)

    def test_01(self):
        self.attendu("01_a_la_main.py", "['2026-07-28']", "['etat_service']", "orion : arrêté")

    def test_02(self):
        self.attendu("02_deux_verites.py", "laisse passer", "serveur crédule     : 200 Redémarrer vega ?", "serveur conforme    : 400 erreur -32020")

    def test_03(self):
        self.attendu("03_demande_en_cours.py", "input_required", "redémarrage demandé", "redémarrage déjà fait", "actions au journal  : 1")

    def test_04(self):
        self.attendu("04_pour_qui_ce_jeton.py", "sans jeton            : 401", "jeton de la facturation: 401", "insufficient_scope")

    def test_05(self):
        self.attendu("05_description_modifiee.py", "a changé : False", "empreinte_de_la_description : rien vu", "empreinte_complete          : outil retiré")

    def test_06(self):
        self.attendu("06_deux_epoques.py", "parle 2026-07-28", "parle 2025-11-25", "abandon : il exige ['2028-01-01']")


if __name__ == "__main__":
    unittest.main()
