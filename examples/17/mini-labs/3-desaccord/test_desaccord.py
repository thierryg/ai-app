import importlib
import os
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
exercice = importlib.import_module(os.environ.get("MODULE", "corrige"))
JOURNAL = "01:00:00 disque à 79 %, seuil d'alerte 90 %\n02:24:16 plus un octet libre\n02:30:00 identifiants rejetés"
DISQUE = {"cause": "disque", "preuve": "02:24:16 plus un octet libre"}
ACCES = {"cause": "acces", "preuve": "02:30:00 identifiants rejetés"}
INVENTE = {"cause": "memoire", "preuve": "02:24:16 mémoire épuisée"}
RIEN = {"cause": "aucune", "preuve": ""}


class Desaccord(unittest.TestCase):
    def trancher(self, a, b, reponse=None):
        self.appels = 0

        def arbitre(*_):
            self.appels += 1
            return reponse
        return exercice.trancher(a, b, JOURNAL, arbitre)

    def test_verifier(self):
        self.assertEqual([exercice.verifier(x, JOURNAL) for x in (DISQUE, INVENTE, RIEN, DISQUE | {"preuve": ""}, DISQUE | {"preuve": "octet"})], [True, False, True, False, False])

    def test_ils_sont_d_accord(self):
        self.assertEqual((self.trancher(DISQUE, dict(DISQUE)), self.appels), ((DISQUE, "accord"), 0))

    def test_un_seul_prouve(self):
        for a, b in ((DISQUE, INVENTE), (INVENTE, DISQUE)):
            self.assertEqual((self.trancher(a, b), self.appels), ((DISQUE, "preuve"), 0))

    def test_deux_preuves_vraies(self):
        self.assertEqual((self.trancher(DISQUE, ACCES, ACCES), self.appels), ((ACCES, "arbitre"), 1))
        self.assertEqual(self.trancher(DISQUE, RIEN, DISQUE), (DISQUE, "arbitre"))

    def test_l_arbitre_aussi_se_trompe(self):
        self.assertEqual(self.trancher(DISQUE, ACCES, INVENTE), (None, "humain"))
        self.assertEqual(self.trancher(DISQUE, ACCES, {"cause": "certificat", "preuve": DISQUE["preuve"]}), (None, "humain"))

    def test_deux_inventions_identiques(self):
        self.assertEqual(self.trancher(INVENTE, dict(INVENTE)), (None, "humain"), "deux agents d'accord peuvent avoir tort ensemble")


if __name__ == "__main__":
    unittest.main()
