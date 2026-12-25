"""SOLUTION=dossier contenant le paquet « service ». Le paquet doit produire EXACTEMENT les deux fichiers de départ, et refuser les fautes de frappe."""
import os
import pathlib
import subprocess
import unittest

import yaml

DEPART = pathlib.Path(__file__).resolve().parents[1] / "depart"
PAQUET = pathlib.Path(os.environ["SOLUTION"]) / "service"


def rendre(*options):
    return subprocess.run(["helm", "template", "x", str(PAQUET), *options], capture_output=True, text=True, check=False)


def objets(texte):
    return {o["kind"]: o for o in yaml.safe_load_all(texte) if o}


class Paquet(unittest.TestCase):
    maxDiff = None

    def test_1_les_deux_environnements(self):
        for nom, options in (("production", []), ("essai", ["-f", str(PAQUET / "essai.yaml")])):
            with self.subTest(nom):
                r = rendre(*options)
                self.assertEqual(r.returncode, 0, r.stderr)
                self.assertEqual(objets(r.stdout), objets((DEPART / f"{nom}.yaml").read_text()))

    def test_2_une_seule_source(self):
        modeles = "".join(f.read_text() for f in (PAQUET / "templates").iterdir())
        for ecrit in ("www.exemple.org", "essai.exemple.org", "512Mi", "2.0.4"):
            self.assertNotIn(ecrit, modeles, "cette valeur doit venir de values.yaml")

    def test_3_les_fautes_sont_refusees(self):
        for option in ("copie=5", "copies=0", "copies=beaucoup", "version=latest", "memoire=512"):
            with self.subTest(option):
                self.assertNotEqual(rendre("--set", option).returncode, 0, "accepté en silence")


if __name__ == "__main__":
    unittest.main()
