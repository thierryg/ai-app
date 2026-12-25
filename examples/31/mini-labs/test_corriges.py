"""Vérifie les corrigés, et que les points de départ échouent bien. Le mini-lab 2 a ses tests dans l'image « navigateur »."""
import importlib.util
import json
import os
import pathlib
import unittest

os.environ["BAC"] = "local"                                    # Les correctifs sont les nôtres.
ICI = pathlib.Path(__file__).resolve().parent


def charger(chemin):
    spec = importlib.util.spec_from_file_location(chemin.stem + chemin.parent.name, chemin)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class Corriges(unittest.TestCase):
    def test_consignes(self):
        v = charger(ICI / "1-consignes" / "verifier_consignes.py")
        lire = lambda d: (ICI / "1-consignes" / d / "AGENTS.md").read_text(encoding="utf-8")
        self.assertEqual(len(v.reproches(lire("depart"))), 14)
        self.assertEqual(v.reproches(lire("corrige")), [])
        self.assertIn("trop long", v.reproches(lire("corrige") + "mot " * 200)[0])

    def test_correctifs(self):
        attendus = {"depart": [True, True, True, True], "corrige": [True, False, False, False]}
        for dossier, verdicts in attendus.items():
            m = charger(ICI / "3-correctif" / dossier / "evaluer.py")
            depart = m.bac.lire_depot(m.CORRECTION / "depot")
            lus = [not m.evaluer(depart, json.loads(f.read_text(encoding="utf-8"))["fichiers"]) for f in sorted((ICI / "3-correctif" / "correctifs").glob("*.json"))]
            self.assertEqual(lus, verdicts)


if __name__ == "__main__":
    unittest.main()
