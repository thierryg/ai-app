import pathlib
import subprocess
import sys
import unittest

ICI = pathlib.Path(__file__).resolve().parent


class Incident(unittest.TestCase):
    def sortie(self, nom):
        return subprocess.run([sys.executable, ICI / nom], capture_output=True, text=True, timeout=30, check=True).stdout

    def test_double(self):
        self.assertIn("2 envois, demande d-7 : approuvée, 0 erreur", self.sortie("double.py"))

    def test_corrige(self):
        for _ in range(10):
            self.assertIn("1 envoi, demande d-7 : approuvée", self.sortie("double_corrige.py"))


if __name__ == "__main__":
    unittest.main()
