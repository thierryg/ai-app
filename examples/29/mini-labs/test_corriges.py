"""Les corrigés passent, les départs échouent."""
import os
import pathlib
import subprocess
import sys
import unittest

ICI = pathlib.Path(__file__).resolve().parent


class Corriges(unittest.TestCase):
    def test_tous(self):
        for lab in ("1-noter", "2-simuler", "3-annuler"):
            for etat, attendu in (("corrige", True), ("depart", False)):
                with self.subTest(f"{lab}/{etat}"):
                    r = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", str(ICI / lab / "tests")], env={**os.environ, "SOLUTION": str(ICI / lab / etat)}, capture_output=True, text=True)
                    self.assertEqual(r.returncode == 0, attendu, r.stderr)


if __name__ == "__main__":
    unittest.main()
