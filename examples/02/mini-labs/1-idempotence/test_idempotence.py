"""MODULE=depart python3 -m unittest … teste votre version ; « corrige » par défaut."""
import importlib
import os
import pathlib
import sys
import unittest
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, str(pathlib.Path(__file__).parent))
module = importlib.import_module(os.environ.get("MODULE", "corrige"))
sys.path.pop(0), sys.modules.pop(module.__name__)


class Idempotence(unittest.TestCase):
    def setUp(self):
        self.p = module.Paiements()

    def test_repetition(self):
        self.assertEqual(self.p.payer("a", 10), self.p.payer("a", 10))
        self.assertEqual(self.p.debits, [10])

    def test_cles_differentes(self):
        self.p.payer("a", 10), self.p.payer("b", 10)
        self.assertEqual(self.p.debits, [10, 10])

    def test_cle_reutilisee(self):
        self.p.payer("a", 10)
        with self.assertRaises(Exception):
            self.p.payer("a", 99)

    def test_demandes_simultanees(self):
        with ThreadPoolExecutor(16) as groupe:
            list(groupe.map(lambda _: self.p.payer("a", 10), range(200)))
        self.assertEqual(self.p.debits, [10])


if __name__ == "__main__":
    unittest.main()
