import pathlib
import re
import subprocess
import sys
import unittest

JOUER = pathlib.Path(__file__).with_name("jouer.py")


def jouer(*options):
    r = subprocess.run([sys.executable, "-W", "ignore", str(JOUER), *options], capture_output=True, text=True, check=True)
    return r.stdout, [float(x) for x in re.findall(r"précision moyenne (\d\.\d+)", r.stdout)]


class Incident(unittest.TestCase):
    def test_la_panne_puis_la_reparation(self):
        sortie, (validation, production) = jouer()
        self.assertGreater(validation, 0.95)
        self.assertLess(production, 0.6)
        self.assertRegex(sortie, r"pic_15j .*(8|9)\d%")
        _, (validation, production) = jouer("--corrige")
        self.assertLess(abs(validation - production), 0.1)


if __name__ == "__main__":
    unittest.main()
