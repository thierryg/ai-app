import importlib
import os
import unittest

m = importlib.import_module(os.environ.get("MODULE", "corrige"))
VIVIER = [{"entree": f"{e} {i}", "attendu": e} for e in ("acces", "reseau", "securite") for i in range(3)]


class Choix(unittest.TestCase):
    def test_equilibre(self):
        self.assertEqual([c["attendu"] for c in m.choisir(VIVIER, ["acces", "reseau", "securite"])],
                         ["acces", "reseau", "securite"])

    def test_entrelaces(self):
        self.assertEqual([c["attendu"] for c in m.choisir(VIVIER, ["reseau", "acces"], 2)],
                         ["reseau", "acces", "reseau", "acces"])

    def test_etiquette_sans_exemple(self):
        with self.assertRaisesRegex(ValueError, "materiel"):
            m.choisir(VIVIER, ["acces", "materiel"])

    def test_fuite_exacte(self):
        self.assertEqual(m.fuites([{"entree": "VPN en panne"}], [{"id": "a", "entree": "VPN en panne"},
                                                                 {"id": "b", "entree": "VPN lent"}]), ["a"])

    def test_fuite_deguisee(self):
        self.assertEqual(m.fuites([{"entree": "Le réseau est coupé."}],
                                  [{"id": "a", "entree": "le  RESEAU est coupe !"}]), ["a"])


if __name__ == "__main__":
    unittest.main()
