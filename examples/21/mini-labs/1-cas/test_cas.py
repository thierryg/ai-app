import importlib
import os
import pathlib
import sys
import unittest

ICI = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(ICI))
CAS = importlib.import_module(os.environ.get("MODULE", "corrige")).CAS
from applications import BONNES, FAUTIVES  # noqa: E402


def echecs(application):
    """Les questions dont la réponse est refusée."""
    refuses = []
    for question, voulus, interdits in CAS:
        reponse = application(question).lower()
        if not all(v.lower() in reponse for v in voulus) or any(i.lower() in reponse for i in interdits):
            refuses.append(question)
    return refuses


class Cas(unittest.TestCase):
    def test_dix_questions_differentes(self):
        self.assertEqual(len({q for q, _, _ in CAS}), 10, "dix cas, tous différents")
        self.assertTrue(all(v or i for _, v, i in CAS), "chaque cas exige ou interdit quelque chose")

    def test_les_bonnes_applications_passent(self):
        for nom, application in BONNES.items():
            with self.subTest(application=nom):
                self.assertEqual(echecs(application), [], "vos cas refusent une bonne réponse")

    def test_les_fautives_sont_vues(self):
        for nom, application in FAUTIVES.items():
            with self.subTest(application=nom):
                self.assertTrue(echecs(application), "aucun de vos cas ne voit cette faute")


if __name__ == "__main__":
    unittest.main()
