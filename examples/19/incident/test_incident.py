import pathlib
import subprocess
import sys
import unittest

ICI = pathlib.Path(__file__).resolve().parent


class Incident(unittest.TestCase):
    def sortie(self, nom):
        return subprocess.run([sys.executable, ICI / nom], capture_output=True, text=True, timeout=30, check=True).stdout

    def test_double(self):
        self.assertIn("2 dossiers pour 1 facture, 0 erreur", self.sortie("double.py"))

    def test_corrige(self):
        sortie = self.sortie("double_corrige.py")
        self.assertIn("1 dossier pour 1 facture", sortie)
        self.assertIn("réponse en moins d'une seconde : True", sortie)


if __name__ == "__main__":
    unittest.main()
