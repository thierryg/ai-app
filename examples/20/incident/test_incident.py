import pathlib
import subprocess
import sys
import unittest

ICI = pathlib.Path(__file__).resolve().parent


def debits(nom):
    sortie = subprocess.run([sys.executable, str(ICI / nom)], capture_output=True, text=True, check=True).stdout
    journal, releve = sortie.split("relevé du voyageur :")
    return journal.count("débit"), releve.count("débit")


class Incident(unittest.TestCase):
    def test_un_debit_au_journal_deux_au_releve(self):
        self.assertEqual(debits("double_paiement.py"), (1, 2))

    def test_corrige(self):
        self.assertEqual(debits("double_paiement_corrige.py"), (1, 1))


if __name__ == "__main__":
    unittest.main()
