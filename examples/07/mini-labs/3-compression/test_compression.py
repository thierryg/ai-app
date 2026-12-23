import importlib
import os
import unittest

m = importlib.import_module(os.environ.get("MODULE", "corrige"))
JOURNAL = [("srv-1", "10"), ("srv-2", "20"), ("srv-1", "11"), ("srv-3", "30"), ("srv-1", "12")]


class Compression(unittest.TestCase):
    def test_derniere_valeur(self):
        self.assertEqual(m.compresser(JOURNAL, 1000, len), (["srv-2 : 20", "srv-3 : 30", "srv-1 : 12"], []))

    def test_budget(self):
        gardees, ecartes = m.compresser(JOURNAL, 20, len)
        self.assertEqual((gardees, ecartes), (["srv-3 : 30", "srv-1 : 12"], ["srv-2"]))

    def test_ligne_trop_longue(self):
        gardees, ecartes = m.compresser([("a", "1"), ("b", "x" * 50)], 10, len)
        self.assertEqual((gardees, ecartes), (["a : 1"], ["b"]))

    def test_vide(self):
        self.assertEqual(m.compresser([], 10, len), ([], []))
        self.assertEqual(m.compresser(JOURNAL, 0, len)[0], [])


if __name__ == "__main__":
    unittest.main()
