import importlib
import json
import os
import pathlib
import unittest

m = importlib.import_module(os.environ.get("MODULE", "corrige"))
MOTS = json.loads((pathlib.Path(__file__).parent / "mots.json").read_text("utf-8"))


class Tableau(unittest.TestCase):
    def test_lignes(self):
        self.assertEqual([[x[4] for x in l] for l in m.lignes([[50, 10, 60, 20, "b"], [0, 11, 9, 21, "a"], [0, 30, 9, 40, "c"]])],
                         [["a", "b"], ["c"]])

    def test_corps(self):
        table = m.tableau(MOTS)
        self.assertEqual(table[1], ["1", "16 janvier", "4 h", "poste 4101"])
        self.assertEqual(table[4], ["Sous-sol", "6 février", "2 h 30", "poste 4110"])
        self.assertEqual(len(table), 5)

    def test_entete_fusionne(self):
        self.assertEqual(m.tableau(MOTS)[0], ["Étage", "Coupure Date", "Coupure Durée", "Contact"])

    def test_anomalies(self):
        table = [["a", "b"], ["1", "4 h"], ["", "ah"]]
        self.assertEqual(m.anomalies(table, {1: r"\d+ h"}), [(2, 0, ""), (2, 1, "ah")])
