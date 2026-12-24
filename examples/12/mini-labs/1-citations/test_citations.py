import importlib
import os
import unittest

m = importlib.import_module(os.environ.get("MODULE", "corrige"))


def verifier(*citations):
    return m.verifier([{"passage": n, "extrait": e} for n, e in citations], m.PASSAGES)


class Citations(unittest.TestCase):
    def test_exacte(self):
        self.assertEqual(verifier((1, "verrouillé pendant 15 minutes")), ["vraie"])

    def test_mise_en_forme_sans_importance(self):
        self.assertEqual(verifier((2, "Certificats  durent 90 jours")), ["vraie"])

    def test_un_chiffre_change(self):
        """Le cas le plus dangereux : tout est juste, sauf le nombre."""
        self.assertEqual(verifier((1, "verrouillé pendant 30 minutes")), ["absente"])

    def test_mauvais_numero(self):
        self.assertEqual(verifier((1, "durent 90 jours"), (7, "durent 90 jours"), (0, "inventé")),
                         ["mauvais passage", "mauvais passage", "absente"])

    def test_extrait_vide(self):
        """Une chaîne vide figure dans tout texte : elle ne prouve rien."""
        self.assertEqual(verifier((1, ""), (1, " ** ")), ["absente", "absente"])
