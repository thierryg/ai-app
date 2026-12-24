import pathlib
import subprocess
import sys
import unittest

ICI = pathlib.Path(__file__).resolve().parent
ATTENDUS = {"01_quelle_heure.py": ["2027-03-28  2 h 30 à Paris : 0 passage(s)", "2027-10-31  2 h 30 à Paris : 2 passage(s)"],
            "02_un_sur_cinq.py": ["0 classées", "4 classées", "dont 1 sans montant"], "03_essais_en_cascade.py": [": 3 appels", ": 9 appels", ": 27 appels"],
            "04_fichier_en_cours.py": ["['4 20']", "rien à lire"], "05_auditer_un_export.py": ["n8n : 5 appels", "Activepieces : 5 appels", "Corbeille                réessaie : oui   en cas d'échec : ARRÊT"],
            "06_ce_qui_a_change.py": ["un seul nœud a changé : Vérifier", ">= 10000"]}


class Exemples(unittest.TestCase):
    def test_sorties(self):
        self.assertEqual(sorted(ATTENDUS), sorted(f.name for f in ICI.glob("0*.py")))
        for nom, extraits in ATTENDUS.items():
            with self.subTest(nom):
                r = subprocess.run([sys.executable, ICI / nom], capture_output=True, text=True, timeout=60)
                self.assertEqual(r.returncode, 0, r.stderr)
                for extrait in extraits:
                    self.assertIn(extrait, r.stdout)


if __name__ == "__main__":
    unittest.main()
