"""L'incident se rejoue à l'identique, et la correction l'empêche."""
import pathlib
import subprocess
import sys
import unittest

ICI = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(ICI))
from jouer_incident import mission  # noqa: E402


class Incident(unittest.TestCase):
    def test_avant(self):
        r, fin = mission()
        self.assertEqual((r["bilan"], fin["etat"]), ("repare", "reussie"))
        self.assertEqual([n for n, s in r["apres"].items() if not s], ["file", "facturation"])
        s = subprocess.run([sys.executable, str(ICI / "jouer_incident.py")], capture_output=True, text=True, check=True).stdout
        self.assertEqual(s, (ICI / "mission.txt").read_text(encoding="utf-8"))

    def test_apres(self):
        r, _ = mission(corrige=True)
        self.assertEqual((r["bilan"], [n for n, s in r["apres"].items() if not s]), ("escalade", ["web-1"]))


if __name__ == "__main__":
    unittest.main()
