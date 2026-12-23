import importlib
import os
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import mesurer  # noqa: E402


class Cache(unittest.TestCase):
    def test_meme_texte_et_plus_rapide(self):
        [(_, sans, avec, egal)] = mesurer.mesurer(importlib.import_module(os.environ.get("MODULE", "corrige")), (256,), 12)
        self.assertTrue(egal, "le cache ne doit jamais changer le texte")
        self.assertGreater(sans / avec, 1.5)


if __name__ == "__main__":
    unittest.main()
