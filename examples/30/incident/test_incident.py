"""L'incident se rejoue à l'identique. La première correction le déplace, la deuxième l'éteint."""
import pathlib
import subprocess
import sys
import unittest

ICI = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(ICI))
from jouer_incident import heure, nuit, UTC  # noqa: E402


class Incident(unittest.TestCase):
    def test_avant(self):
        s = subprocess.run([sys.executable, str(ICI / "jouer_incident.py")], capture_output=True, text=True, check=True).stdout
        self.assertEqual(s, (ICI / "nuit.txt").read_text(encoding="utf-8"))
        self.assertIn("astreinte réveillée", s)

    def test_corrections(self):
        i = nuit("fenetre")[0]["incidents"]
        self.assertEqual([heure(x["debut"], UTC) for x in i], ["02 h 10"])
        self.assertEqual(nuit("corrige")[0], {"incidents": [], "silence": 154})


if __name__ == "__main__":
    unittest.main()
