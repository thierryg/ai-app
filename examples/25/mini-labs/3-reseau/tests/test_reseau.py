"""SOLUTION=dossier contenant regles.yaml."""
import os
import pathlib
import sys
import unittest

import yaml

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from joindre import PODS, ouvert  # noqa: E402

REGLES = [o for o in yaml.safe_load_all((pathlib.Path(os.environ["SOLUTION"]) / "regles.yaml").read_text()) if o]
PERMIS = {("dehors", "web"), ("web", "api"), ("api", "base")}


class Reseau(unittest.TestCase):
    def test_1_seul_le_chemin_voulu(self):
        for but, port in (("web", 8080), ("api", 8000), ("base", 5432)):
            for source in PODS:
                if source != but:
                    with self.subTest(f"{source} → {but}"):
                        self.assertEqual(ouvert(REGLES, source, but, port), (source, but) in PERMIS)

    def test_2_un_autre_port_reste_ferme(self):
        self.assertFalse(ouvert(REGLES, "api", "base", 22))
        self.assertFalse(ouvert(REGLES, "web", "api", 9000))

    def test_3_le_dns(self):
        for source in ("web", "api", "base"):
            self.assertTrue(ouvert(REGLES, source, "dns", 53, "UDP"), f"{source} ne sait plus trouver un nom")
        self.assertFalse(ouvert(REGLES, "api", "voisin", 53, "UDP"), "« et » ou « ou » ? Comptez les tirets")

    def test_4_rien_ne_sort(self):
        self.assertFalse(ouvert(REGLES, "base", "dehors", 443))
        self.assertFalse(ouvert(REGLES, "intrus", "voisin", 80))


if __name__ == "__main__":
    unittest.main()
