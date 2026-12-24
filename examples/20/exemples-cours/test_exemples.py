import importlib
import pathlib
import subprocess
import sys
import unittest

ICI = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(ICI))


def lancer(nom):
    return subprocess.run([sys.executable, str(ICI / nom)], capture_output=True, text=True, check=True).stdout


class Exemples(unittest.TestCase):
    def test_01(self):
        sortie = lancer("01_machine_a_etats.py")
        self.assertIn("c'est un cycle", sortie)
        self.assertIn("« corriger » est interdit dans l'état « réservé »", sortie)

    def test_02_rien_n_est_refait_sauf_l_etape_coupee(self):
        sortie = lancer("02_journal.py")
        self.assertEqual([sortie.count(f"j'exécute : {n}") for n in ("lire", "réserver le train", "réserver l'hôtel", "payer")], [1, 1, 2, 1])

    def test_03(self):
        sortie = lancer("03_ecart.py")
        self.assertIn("le journal dit « appeler l'agence », le code demande « écrire à l'agence »", sortie)
        self.assertIn("corrige  relancé à 19 h : réservation fait", sortie)

    def test_04(self):
        m = importlib.import_module("04_saga")
        self.assertEqual(m.essayer(False, "hôtel", True), ["hôtel"])
        self.assertEqual({tuple(m.essayer(True, e, f)) for e in ("train", "hôtel", "paiement") for f in (True, False)}, {()})

    def test_05(self):
        m = importlib.import_module("05_fenetre")
        instants = ("avant d'agir", "entre agir et noter", "après avoir noté")
        self.assertEqual([m.essai(None, i) for i in instants], [1, 2, 1])
        self.assertEqual([m.essai("k", i) for i in instants], [1, 1, 1])

    def test_06(self):
        m = importlib.import_module("06_reprises")
        self.assertEqual(m.essais_en(60), 6)
        lancer("06_reprises.py")


if __name__ == "__main__":
    unittest.main()
