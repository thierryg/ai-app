"""Les six exemples tournent, et disent ce que le cours raconte."""
import pathlib
import re
import subprocess
import sys
import unittest

ICI = pathlib.Path(__file__).parent


def lancer(nom):
    return subprocess.run([sys.executable, str(next(ICI.glob(f"{nom}_*.py")))], capture_output=True, text=True, check=True).stdout


class Exemples(unittest.TestCase):
    def test_probleme(self):
        t = lancer("01")
        self.assertRegex(t, r"ne jamais alerter +89\.0% +0\.00")
        self.assertRegex(t, r"règle de trois .* 676")

    def test_fuite(self):
        hasard, deux, lissee, juste = map(float, re.findall(r" (0\.\d{3}) ", lancer("02")))
        self.assertGreater(deux, hasard)
        self.assertGreater(min(hasard, lissee), juste + 0.03)

    def test_versionner(self):
        t = lancer("03")
        self.assertEqual((t.count("inchangé"), t.count("exécuté")), (4, 4))

    def test_mesures(self):
        self.assertIn("20 paires bien rangées sur 24 = 0.83", lancer("04"))

    def test_derive(self):
        self.assertIn("20 variables : 27 alertes", lancer("05"))

    def test_decalage(self):
        self.assertRegex(lancer("06"), r"fraction +0 +570 +0")


if __name__ == "__main__":
    unittest.main()
