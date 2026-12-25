import json
import pathlib
import unittest
from unittest import mock

import corpus
import mesurer
import preuve

LOCAL = lambda code: corpus.reussit(code, "")                  # Nos propres tests : pas besoin de conteneur.


class Corpus(unittest.TestCase):
    def test_la_verite_est_prouvee(self):
        noms = corpus.cas()
        self.assertEqual((len(noms), sum(corpus.verite(n)["ligne"] is None for n in noms)), (20, 10))
        for nom in noms:
            with self.subTest(nom):
                self.assertEqual(preuve.juger(corpus.lire(nom, "avant.py"), corpus.lire(nom, "apres.py"), corpus.lire(nom, "test_cas.py"), LOCAL),
                                 "prouvée" if corpus.verite(nom)["ligne"] else "passe encore après")

    def test_la_ligne_attendue_est_visible(self):
        for nom in corpus.cas():
            if ligne := corpus.verite(nom)["ligne"]:
                self.assertIn("+" + corpus.lire(nom, "apres.py").splitlines()[ligne - 1], corpus.modification(nom).splitlines())


class Preuve(unittest.TestCase):
    def test_les_mauvaises_preuves(self):
        a, b = "def f(x):\n    return x\n", "def f(x):\n    return -x\n"
        for test, attendu in (("assert f(1) == 1", "prouvée"), ("assert f(1) == 2", "échoue déjà avant"), ("assert f(0) == 0", "passe encore après"), ("f(1)", "aucun test"), ("", "aucun test"), ("assert (", "test illisible"),
                              ("def f(x):\n    return x\nassert f(1) == 1", "passe encore après")):
            with self.subTest(test):
                self.assertEqual(preuve.juger(a, b, test, LOCAL), attendu)

    def test_prouver(self):
        with mock.patch.object(preuve, "demander", return_value=({"test": "assert f(1) == 1"}, 10)):
            self.assertEqual(preuve.prouver("def f(x):\n    return x\n", "def f(x):\n    return 0\n", {"ligne": 2, "probleme": "p", "scenario": "s"}, LOCAL)[0], "prouvée")
        with mock.patch.object(preuve, "demander", return_value=({}, 10)):
            self.assertEqual(preuve.prouver("", "", {"ligne": 2, "probleme": "p", "scenario": "s"}, LOCAL)[0], "aucun test")


class Comptes(unittest.TestCase):
    def test_compter(self):
        lu = lambda cas, *lignes: {"cas": cas, "contrat": {"remarques": [{"ligne": n} for n in lignes], "non_relus": [], "secondes": 1}}
        c = mesurer.compter([lu("d02-pagination", 3, 5, 9), lu("d03-remise", 1), lu("s01-renommer"), lu("s02-extraire", 2)], "contrat")
        self.assertEqual((c["remarques"], c["justes"], c["vus"], c["fautives"], c["tranquilles"], c["saines"]), (5, 2, 1, 2, 1, 2))
        bas, haut = mesurer.intervalle(7, 10)
        self.assertEqual((round(bas, 2), round(haut, 2)), (0.4, 0.89))

    def test_les_regles_sont_lisibles(self):
        regles = json.loads((pathlib.Path(__file__).resolve().parents[2] / "donnees" / "relecture.json").read_text(encoding="utf-8"))
        self.assertIn(regles["gravite_min"], ("bloquant", "important", "mineur"))


if __name__ == "__main__":
    unittest.main()
