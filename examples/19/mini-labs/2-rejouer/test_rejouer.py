import importlib
import os
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
module = importlib.import_module(os.environ.get("MODULE", "corrige"))


class Rejouer(unittest.TestCase):
    def setUp(self):
        self.lus, self.classes, self.panne, self.journal = [], [], True, []
        self.etapes = [("lire", self.lire), ("classer", self.classer)]
        self.documents = [{"id": f"d-{n}", "texte": "84,50"} for n in range(100)]
        self.documents[41]["texte"] = "douze euros"

    def lire(self, d):
        self.lus.append(d["id"])
        d["montant"] = float(d.pop("texte").replace(",", "."))   # Abîme son entrée, comme beaucoup de nœuds.
        return d

    def classer(self, d):
        if self.panne and d["id"] in ("d-7", "d-8"):
            raise ConnectionError("bureau")
        self.classes.append(d["id"])
        return d

    def jouer(self):
        module.passer(self.documents, self.etapes, self.journal)

    def test_une_erreur_n_arrete_que_son_document(self):
        self.jouer()
        self.assertEqual((len(self.journal), len(self.classes)), (100, 97))

    def test_la_donnee_fautive(self):
        self.jouer()
        [ligne] = [x for x in self.journal if x["etape"] == "lire"]
        self.assertEqual((ligne["id"], ligne["entree"]), ("d-41", {"id": "d-41", "texte": "douze euros"}))
        self.assertIn("douze euros", ligne["erreur"])

    def test_rejouer_seulement_les_fautifs(self):
        self.jouer()
        self.panne = False
        self.assertEqual(module.rejouer(self.journal, self.etapes, {"d-41": {"texte": "12,00"}}), 3)
        self.assertEqual(sorted(self.classes), sorted(f"d-{n}" for n in range(100)))
        self.assertEqual(self.lus.count("d-7"), 1)               # « lire » avait réussi : on ne la refait pas.

    def test_rejouer_deux_fois(self):
        self.jouer()
        self.panne = False
        module.rejouer(self.journal, self.etapes, {"d-41": {"texte": "12,00"}})
        self.assertEqual(module.rejouer(self.journal, self.etapes, {}), 0)
        self.assertEqual(len(self.classes), 100)

    def test_toujours_en_panne(self):
        self.jouer()
        self.assertEqual(module.rejouer(self.journal, self.etapes, {}), 0)
        self.assertEqual(len(self.journal), 103)


if __name__ == "__main__":
    unittest.main()
