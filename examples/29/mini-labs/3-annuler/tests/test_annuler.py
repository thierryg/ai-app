import os
import sys
import unittest

sys.path.insert(0, os.environ["SOLUTION"])
from annuler import annuler, preparer  # noqa: E402


class Annuler(unittest.TestCase):
    def setUp(self):
        self.monde, self.sourd, self.casse = {}, set(), set()

    def agir(self, outil, cible, valeur):
        if cible in self.casse:
            raise RuntimeError("délai dépassé")
        if cible not in self.sourd:
            self.monde[cible] = valeur if outil == "regler" else outil

    def test_du_dernier_au_premier(self):
        gestes, restent = preparer([("regler", "web-1", 448), ("regler", "web-1", 576), ("arreter", "file", None)])
        self.assertEqual((gestes, restent), ([("demarrer", "file", None), ("regler", "web-1", 576), ("regler", "web-1", 448)], []))
        self.assertEqual(annuler(gestes, self.agir, self.monde.get), (gestes, []))
        self.assertEqual(self.monde, {"web-1": 448, "file": "demarrer"})

    def test_irreversibles(self):
        self.assertEqual(preparer([("purger", "web-1", None), ("regler", "web-2", None), ("demarrer", "file", None)]),
                         ([("arreter", "file", None)], [("regler", "web-2"), ("purger", "web-1")]))

    def test_echec_au_milieu(self):
        self.casse = {"file"}
        gestes = [("regler", "web-1", 448), ("demarrer", "file", None), ("regler", "web-2", 512)]
        self.assertEqual(annuler(gestes, self.agir, self.monde.get), (gestes[:1], gestes[1:]))
        self.assertNotIn("web-2", self.monde)

    def test_l_outil_dit_oui_et_ne_fait_rien(self):
        self.sourd = {"web-1"}
        gestes = [("regler", "web-1", 448)]
        self.assertEqual(annuler(gestes, self.agir, self.monde.get), ([], gestes))


if __name__ == "__main__":
    unittest.main()
