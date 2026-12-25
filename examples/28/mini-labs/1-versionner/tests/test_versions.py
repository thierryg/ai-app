import os
import subprocess
import sys
import unittest

sys.path.insert(0, os.environ["SOLUTION"])
from versions import comparables, expliquer, nommer  # noqa: E402

V = {"prompt": "Une phrase.", "modele": "petit-1", "parametres": {"temperature": 0, "max_tokens": 80}, "index": ["a", "b"], "jeu": ["q1"]}


class Versions(unittest.TestCase):
    def test_meme_contenu(self):
        self.assertEqual(nommer(V), nommer(dict(reversed(V.items())) | {"parametres": {"max_tokens": 80, "temperature": 0}}))
        self.assertRegex(nommer(V), r"^[0-9a-f]{12}$")

    def test_autre_machine(self):
        code = f"from versions import nommer; print(nommer({V!r}))"
        noms = {subprocess.run([sys.executable, "-c", code], cwd=os.environ["SOLUTION"], env=os.environ | {"PYTHONHASHSEED": str(g)}, capture_output=True, text=True).stdout for g in (1, 2)}
        self.assertEqual(noms, {nommer(V) + "\n"})

    def test_chaque_piece_compte(self):
        autres = [V | {p: x} for p, x in (("prompt", "Une phrase. "), ("modele", "petit-2"), ("parametres", {"temperature": 0.1, "max_tokens": 80}), ("index", ["b", "a"]), ("jeu", ["q1", "q2"]))]
        self.assertEqual(len({nommer(x) for x in [V, *autres]}), 6)

    def test_pieces_melangees(self):
        """Le même texte, déplacé d'une pièce à l'autre, n'est pas la même version."""
        self.assertNotEqual(nommer(V | {"prompt": "x", "modele": ""}), nommer(V | {"prompt": "", "modele": "x"}))

    def test_piece_oubliee(self):
        for mauvaise in ({k: x for k, x in V.items() if k != "index"}, V | {"note": "essai"}):
            with self.assertRaises(ValueError):
                nommer(mauvaise)

    def test_expliquer(self):
        self.assertEqual(expliquer(V, V), [])
        self.assertEqual(expliquer(V, V | {"jeu": [], "prompt": ""}), ["prompt", "jeu"])

    def test_comparables(self):
        self.assertTrue(comparables(V, V | {"prompt": ""}))
        self.assertFalse(comparables(V, V | {"jeu": ["q1", "q2"]}))


if __name__ == "__main__":
    unittest.main()
