"""Les mini-labs sans modèle. Le premier, avec Whisper, est testé à part, dans l'image « voix »."""
import pathlib
import sys
import unittest

ICI = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(ICI / "2-document"))
import controler  # noqa: E402


class Document(unittest.TestCase):
    def verdicts(self, module):
        return {n: controler.controler(module, ICI / "2-document/lectures" / f"{n}.json") for n in "abcd"}

    def test_depart_accepte_tout(self):
        self.assertEqual(set(map(len, self.verdicts("depart").values())), {0})

    def test_corrige(self):
        v = self.verdicts("corrige")
        self.assertEqual({n for n in v if v[n]}, {"a", "b", "c"})
        self.assertTrue(all("catalogue" in x for x in v["a"]))          # Les nombres étaient justes : seul le catalogue voit la faute.
        self.assertIn("lisse de rechange", v["a"][-1])

    def test_nombre_illisible(self):
        import corrige
        facture = {"lignes": [{"article": "A", "quantite": 2, "prix": None, "montant": None}], "total": 7}
        self.assertEqual(corrige.reproches(facture, ["A"]), ["ligne 1 : un nombre illisible"])


if __name__ == "__main__":
    unittest.main()
