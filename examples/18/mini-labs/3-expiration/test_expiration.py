import concurrent.futures
import importlib
import os
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
Demande = importlib.import_module(os.environ.get("MODULE", "corrige")).Demande


class Expiration(unittest.TestCase):
    def setUp(self):
        self.t = 0.0
        self.d = Demande(100, lambda: self.t)

    def test_le_silence_n_est_pas_un_accord(self):
        vus = []
        for self.t in (0, 79, 80, 99, 100, 5000):
            vus.append(self.d.etat())
        self.assertEqual(vus, ["en attente", "en attente", "à relancer", "à relancer", "expirée", "expirée"])
        self.assertFalse(self.d.executable())

    def test_trop_tard(self):
        self.t = 100
        self.assertEqual(self.d.repondre(True, "ana"), "expirée")
        self.assertFalse(self.d.executable())

    def test_refus(self):
        self.assertEqual(self.d.repondre(False, "ana"), "refusée")
        self.assertFalse(self.d.executable())

    def test_une_seule_fois(self):
        self.d.repondre(True, "ana")
        self.assertEqual(self.d.repondre(True, "ana"), "acceptée")
        with concurrent.futures.ThreadPoolExecutor(8) as p:
            self.assertEqual(sum(p.map(lambda _: self.d.executable(), range(50))), 1)

    def test_avis_contraire(self):
        self.d.repondre(False, "ana")
        with self.assertRaises(ValueError):
            self.d.repondre(True, "léo")
        self.assertEqual(self.d.etat(), "refusée")

    def test_un_accord_vieillit(self):
        self.t = 50
        self.d.repondre(True, "ana")
        self.t = 151
        self.assertEqual(self.d.etat(), "acceptée")
        self.assertFalse(self.d.executable())


if __name__ == "__main__":
    unittest.main()
