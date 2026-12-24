import importlib
import os
import pathlib
import sys
import time
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
m = importlib.import_module(os.environ.get("MODULE", "corrige"))


class Spans(unittest.TestCase):
    def setUp(self):
        m.FINIS.clear()

    def finis(self):
        return {s["nom"]: s for s in m.FINIS}

    def test_1_un_span_a_une_duree_et_des_attributs(self):
        with m.span("chat", modele="qwen") as s:
            time.sleep(0.01)
            s["attributs"]["jetons"] = 12                 # Certains attributs ne sont connus qu'à la fin.
        s = self.finis()["chat"]
        self.assertGreaterEqual(s["fin"] - s["debut"], 10_000_000)
        self.assertEqual(s["attributs"], {"modele": "qwen", "jetons": 12})
        self.assertRegex(s["trace"], r"^[0-9a-f]{32}$")
        self.assertRegex(s["id"], r"^[0-9a-f]{16}$")

    def test_2_les_enfants_connaissent_leur_parent(self):
        with m.span("agent"):
            with m.span("chat"):
                pass
            with m.span("outil"):
                pass
        f = self.finis()
        self.assertIsNone(f["agent"]["parent"])
        self.assertEqual([f["chat"]["parent"], f["outil"]["parent"]], [f["agent"]["id"]] * 2, "deux frères, pas une chaîne")
        self.assertEqual(len({s["trace"] for s in m.FINIS}), 1)

    def test_3_une_erreur_est_notee_puis_repart(self):
        with self.assertRaises(ValueError):
            with m.span("agent"):
                with m.span("outil"):
                    raise ValueError("jean@exemple.fr")
        f = self.finis()
        self.assertEqual([f["outil"]["erreur"], f["agent"]["erreur"]], ["ValueError", "ValueError"])
        self.assertIn("fin", f["outil"])
        self.assertNotIn("jean", repr(m.FINIS))

    def test_4_apres_une_erreur_une_nouvelle_trace(self):
        try:
            with m.span("premiere"):
                raise KeyError
        except KeyError:
            pass
        with m.span("seconde"):
            pass
        f = self.finis()
        self.assertIsNone(f["seconde"]["parent"], "le span en erreur est resté ouvert")
        self.assertNotEqual(f["premiere"]["trace"], f["seconde"]["trace"])


if __name__ == "__main__":
    unittest.main()
