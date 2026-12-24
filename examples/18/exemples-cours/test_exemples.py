import pathlib
import subprocess
import sys
import unittest

ICI = pathlib.Path(__file__).resolve().parent
ATTENDUS = {"01_attendre_sans_rien_voir.py": ["21.0 s  |       21.0 s", "0.2 s  |        7.0 s"], "02_lire_un_flux.py": ["Le café est prêt."],
            "03_evenement_perdu.py": ["Ne redémarrez la la base.", "2 manque, 3 reçu deux fois"], "04_trier_les_demandes.py": ["20 questions", " 9 questions", " 4 questions  /!\\"],
            "05_ce_que_l_on_signe.py": ["fait, 98 personnes", "rien n'est fait"], "06_registre.py": ["rompu entre les lignes 1 et 2", "la fin manque"]}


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
