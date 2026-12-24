import importlib
import os
import unittest

m = importlib.import_module(os.environ.get("MODULE", "corrige"))


class Effacer(unittest.TestCase):
    def setUp(self):
        self.a = m.Application()
        self.a.ecrire("alice", "ornithorynque un", "rouge")
        self.a.ecrire("bob", "marmotte", "rouge")
        self.a.ecrire("alice", "ornithorynque deux", "rouge")
        self.a.ecrire("alice2", "belette", "bleue")

    def test_les_comptes(self):
        self.assertEqual(m.effacer(self.a, "alice"), {"messages": 2, "index": 2, "cache": 2, "resumes": 1, "journal": 2})
        self.assertEqual(set(m.effacer(self.a, "alice").values()), {0})

    def test_plus_une_trace(self):
        self.assertGreater(m.traces(self.a, ["ornithorynque"]), 0)
        m.effacer(self.a, "alice")
        self.assertEqual(m.traces(self.a, ["ornithorynque", "'alice'", "qui=alice "]), 0)

    def test_les_autres_restent(self):
        m.effacer(self.a, "alice")
        self.assertEqual([x and x["texte"] for x in self.a.messages], [None, "marmotte", None, "belette"])
        self.assertEqual(sorted(self.a.index), [1, 3])
        self.assertEqual(list(self.a.cache), ["marmotte", "belette"])
        self.assertEqual(list(self.a.resumes), ["bleue"])
        self.assertIn("qui=alice2 texte=belette", self.a.journal)

    def test_le_journal_garde_ses_lignes_sans_la_personne(self):
        m.effacer(self.a, "alice")
        m.effacer(self.a, "bob")
        self.assertEqual([l.split()[0] for l in self.a.journal], ["qui=efface-1", "qui=efface-2", "qui=efface-1", "qui=alice2"])

    def test_la_preuve_voit_un_meuble_ajoute_demain(self):
        m.effacer(self.a, "alice")
        self.a.brouillons = {"x": "ornithorynque"}
        self.assertEqual(m.traces(self.a, ["ornithorynque"]), 1)


if __name__ == "__main__":
    unittest.main()
