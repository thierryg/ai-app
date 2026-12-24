import importlib
import json
import os
import pathlib
import tempfile
import unittest
from unittest import mock

m = importlib.import_module(os.environ.get("MODULE", "corrige"))
ETAPES = ["purger", "redémarrer", "prévenir"]


class Coupure(BaseException):
    """Comme une coupure de courant : « except Exception » ne la voit pas."""


class Reprise(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.fichier, self.appels = pathlib.Path(d.name) / "m1.json", []

    def agir(self, nom, cle):
        self.appels.append((nom, cle, json.loads(self.fichier.read_text(encoding="utf-8"))["en_cours"] if self.fichier.exists() else None))

    def test_aller_et_retour(self):
        self.assertEqual(m.restaurer(self.fichier), {"faites": [], "en_cours": None})
        m.enregistrer(self.fichier, {"faites": ["é"], "en_cours": None})
        self.assertEqual(m.restaurer(self.fichier), {"faites": ["é"], "en_cours": None})

    def test_une_coupure_pendant_l_ecriture_laisse_l_ancien_etat(self):
        m.enregistrer(self.fichier, {"faites": ["purger"], "en_cours": None})
        for fonction in ("os.fsync", "os.replace"):
            with mock.patch(fonction, side_effect=Coupure) as appelee:
                with self.assertRaises(Coupure):
                    m.enregistrer(self.fichier, {"faites": ["purger", "redémarrer"], "en_cours": None})
                self.assertTrue(appelee.called)
            self.assertEqual(json.loads(self.fichier.read_text(encoding="utf-8"))["faites"], ["purger"])

    def test_l_intention_est_ecrite_avant_l_action(self):
        m.conduire(self.fichier, ETAPES, self.agir)
        self.assertEqual([(nom, en_cours) for nom, _, en_cours in self.appels], [(e, e) for e in ETAPES])

    def test_coupe_puis_repris(self):
        def coupe(nom, cle):
            self.agir(nom, cle)
            if nom == "redémarrer":
                raise Coupure
        with self.assertRaises(Coupure):
            m.conduire(self.fichier, ETAPES, coupe)
        self.assertEqual(m.restaurer(self.fichier), {"faites": ["purger"], "en_cours": "redémarrer"})
        self.assertEqual(m.conduire(self.fichier, ETAPES, self.agir), {"faites": ETAPES, "en_cours": None})
        self.assertEqual([a[0] for a in self.appels], ["purger", "redémarrer", "redémarrer", "prévenir"])
        self.assertEqual(self.appels[1][1], self.appels[2][1])
        self.assertEqual(len({a[1] for a in self.appels}), 3)

    def test_une_mission_finie_ne_fait_plus_rien(self):
        m.conduire(self.fichier, ETAPES, self.agir)
        m.conduire(self.fichier, ETAPES, self.agir)
        self.assertEqual(len(self.appels), 3)


if __name__ == "__main__":
    unittest.main()
