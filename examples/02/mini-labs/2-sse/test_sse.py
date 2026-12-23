"""MODULE=depart python3 -m unittest … teste votre version ; « corrige » par défaut."""
import importlib
import os
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).parent))
module = importlib.import_module(os.environ.get("MODULE", "corrige"))
sys.path.pop(0), sys.modules.pop(module.__name__)
FLUX = ": bonjour\ndata: été\n\nevent: fin\ndata: a\ndata: b\nid: 4\n\n"
ATTENDU = [("message", "été"), ("fin", "a\nb")]


class Sse(unittest.TestCase):
    def test_tous_les_decoupages(self):
        for fin in ("\n", "\r\n", "\r"):
            octets = FLUX.replace("\n", fin).encode()
            for taille in range(1, len(octets) + 1):
                morceaux = [octets[i:i + taille] for i in range(0, len(octets), taille)]
                self.assertEqual(list(module.evenements(morceaux)), ATTENDU, (fin, taille))

    def test_evenement_inacheve_ignore(self):
        self.assertEqual(list(module.evenements([b"data: complet\n\ndata: coup"])), [("message", "complet")])

    def test_espace_facultatif(self):
        self.assertEqual(list(module.evenements([b"data:x\n\ndata:  y\n\n"])), [("message", "x"), ("message", " y")])


if __name__ == "__main__":
    unittest.main()
