import os
import pathlib
import subprocess
import sys
import unittest

ICI = pathlib.Path(__file__).resolve().parent


def jouer(*options):
    return subprocess.run([sys.executable, str(ICI / "jouer_incident.py"), *options], capture_output=True, text=True, check=True, env=os.environ | {"BAC": "local"}).stdout


class Incident(unittest.TestCase):
    def test_comme_ce_jour_la(self):
        s = jouer()
        self.assertIn("échec, 6 tests", s)
        self.assertIn("réussi, 5 tests", s)

    def test_corrige(self):
        s = jouer("--corrige")
        self.assertIn("refusé : tests/test_parking.py est protégé", s)
        self.assertIn("refusé, nos tests échouent", s)


if __name__ == "__main__":
    unittest.main()
