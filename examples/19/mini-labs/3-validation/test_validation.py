import concurrent.futures
import importlib
import os
import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
Attentes = importlib.import_module(os.environ.get("MODULE", "corrige")).Attentes
DOSSIER = {"id": "d-2", "montant": 4200}


class Validation(unittest.TestCase):
    def setUp(self):
        self.dossier = tempfile.TemporaryDirectory()
        self.addCleanup(self.dossier.cleanup)
        self.t = 0.0
        self.a = self.ouvrir()

    def ouvrir(self):
        a = Attentes(os.path.join(self.dossier.name, "attentes.sqlite"), lambda: self.t, 100)
        self.addCleanup(a.base.close)
        return a

    def test_accord_apres_un_redemarrage(self):
        jeton = self.a.suspendre(DOSSIER)
        self.assertEqual(self.ouvrir().reprendre(jeton, True), (200, DOSSIER))

    def test_refus(self):
        self.assertEqual(self.a.reprendre(self.a.suspendre(DOSSIER), False), (200, None))

    def test_jeton(self):
        jetons = {self.a.suspendre(DOSSIER) for _ in range(20)}
        self.assertEqual(len(jetons), 20)
        self.assertTrue(all(len(j) >= 22 for j in jetons))       # Au moins 128 bits.
        self.assertEqual(self.a.reprendre("1", True), (404, None))

    def test_une_seule_reponse(self):
        jeton = self.a.suspendre(DOSSIER)
        with concurrent.futures.ThreadPoolExecutor(8) as p:
            codes = [c for c, _ in p.map(lambda _: self.a.reprendre(jeton, True), range(8))]
        self.assertEqual((codes.count(200), codes.count(409)), (1, 7))

    def test_trop_tard(self):
        jeton = self.a.suspendre(DOSSIER)
        self.t = 100
        self.assertEqual(self.a.reprendre(jeton, True), (410, None))
        self.assertEqual(self.a.expirees(), [DOSSIER])
        self.assertEqual(self.a.expirees(), [])
        self.assertEqual(self.a.reprendre(jeton, True), (410, None))

    def test_ce_qui_a_recu_une_reponse_n_expire_pas(self):
        self.a.reprendre(self.a.suspendre(DOSSIER), True)
        self.t = 500
        self.assertEqual(self.a.expirees(), [])


if __name__ == "__main__":
    unittest.main()
