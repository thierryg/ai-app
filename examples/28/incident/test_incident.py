import pathlib
import subprocess
import sys
import unittest

ICI = pathlib.Path(__file__).resolve().parent


class Incident(unittest.TestCase):
    def jouer(self, *options):
        r = subprocess.run([sys.executable, str(ICI / "jouer.py"), *options], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout

    def test_traces(self):
        """Le fichier donné aux étudiants est bien la sortie du programme."""
        self.assertEqual(self.jouer(), (ICI / "traces.txt").read_text(encoding="utf-8"))

    def test_corrige(self):
        s = self.jouer("--corrige")
        self.assertIn("index refusé : 108 → 87 passages", s)
        self.assertIn("\n0 réponses ont changé", s)


if __name__ == "__main__":
    unittest.main()
