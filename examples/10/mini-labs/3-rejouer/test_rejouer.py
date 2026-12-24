import importlib
import itertools
import os
import unittest

m = importlib.import_module(os.environ.get("MODULE", "corrige"))


def msg(source, version, texte):
    return {"source": source, "version": version, "texte": texte}


class Rejouer(unittest.TestCase):
    def test_rejouer_ne_change_rien(self):
        base = m.ouvrir()
        self.assertTrue(m.appliquer(base, msg("a", 1, "x")))
        self.assertFalse(m.appliquer(base, msg("a", 1, "x")))
        self.assertEqual(m.contenu(base), {"a": "x"})

    def test_mise_a_jour(self):
        base = m.ouvrir()
        m.appliquer(base, msg("a", 1, "x"))
        self.assertTrue(m.appliquer(base, msg("a", 2, "y")))
        self.assertEqual(m.contenu(base), {"a": "y"})

    def test_tous_les_ordres(self):
        for ordre in itertools.permutations([msg("a", 1, "x"), msg("a", 2, "y"), msg("a", 3, None), msg("b", 1, "z")]):
            base = m.ouvrir()
            for message in ordre:
                m.appliquer(base, message)
            self.assertEqual(m.contenu(base), {"b": "z"})
