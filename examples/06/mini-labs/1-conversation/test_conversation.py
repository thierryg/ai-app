import importlib
import os
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).parent))
Conversation = importlib.import_module(os.environ.get("MODULE", "corrige")).Conversation


class Tests(unittest.TestCase):
    def setUp(self):
        self.recus = []

    def creer(self, budget=100, appeler=None):
        def echo(messages):
            self.recus.append([m["content"] for m in messages])
            return f"r-{messages[-1]['content']}"
        return Conversation("consigne", appeler or echo, lambda texte: len(texte.split()), budget)

    def test_le_modele_revoit_tout(self):
        c = self.creer()
        c.demander("q1")
        c.demander("q2")
        self.assertEqual(self.recus[1], ["consigne", "q1", "r-q1", "q2"])

    def test_les_roles_alternent(self):
        c = self.creer()
        c.demander("q1")
        self.assertEqual([m["role"] for m in c.messages("q2")], ["system", "user", "assistant", "user"])

    def test_les_plus_anciens_partent_par_paires(self):
        c = self.creer(budget=7)  # consigne 1, question 1 : il reste 5, soit deux tours de 2.
        for i in range(1, 5):
            c.demander(f"q{i}")
        self.assertEqual(self.recus[3], ["consigne", "q2", "r-q2", "q3", "r-q3", "q4"])

    def test_un_echec_ne_laisse_pas_de_trace(self):
        def panne(_):
            raise OSError
        c = self.creer(appeler=panne)
        with self.assertRaises(OSError):
            c.demander("q1")
        self.assertEqual(len(c.messages("q1")), 2)

    def test_question_trop_longue(self):
        with self.assertRaises(ValueError):
            self.creer(budget=3).demander("un deux trois quatre")
