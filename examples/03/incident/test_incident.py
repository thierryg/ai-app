import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import reproduire as r  # noqa: E402


class Incident(unittest.TestCase):
    def echecs(self, version, *elements):
        return [e.split(" : ")[0] for e in r.resumer(r.jouer(version, {n: r.POSTE[n] for n in elements}))]

    def test_projet(self):
        self.assertEqual(self.echecs("projet", *r.POSTE), [])
        self.assertEqual(sorted(self.echecs("projet")), ["test_entete", "test_jour", "test_total"])
        self.assertEqual(sorted(self.echecs("projet", "TZ")), ["test_entete", "test_total"])

    def test_corrige(self):
        self.assertEqual(self.echecs("corrige", *r.POSTE), [])
        self.assertEqual(self.echecs("corrige"), [])


if __name__ == "__main__":
    unittest.main()
