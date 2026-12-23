import json
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest

VEILLE = pathlib.Path(__file__).with_name("veille.py")
RELEVE = {"changements": [{"nom": "A", "avant": "actif", "apres": "archivé"}, {"nom": "B", "avant": "actif", "apres": "peu actif"}],
          "deplaces": [], "non_verifies": ["C"], "verifies": 2}


class Veille(unittest.TestCase):
    def setUp(self):
        self.temporaire = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporaire.cleanup)
        self.base = pathlib.Path(self.temporaire.name)
        self.catalogue = self.base / "catalogue.json"
        self.catalogue.write_text(json.dumps([{"nom": n, "etat": "actif", "depot": f"https://github.com/{n}/{n}"} for n in "ABC"]))
        faux = self.base / "faux.py"
        faux.write_text(f"import sys\nprint({json.dumps(RELEVE)!r})\nsys.exit(1)\n")
        self.env = {**os.environ, "OBSERVATOIRE": f"{sys.executable} {faux}"}
        self.suivi = self.base / "suivi"

    def lancer(self, *arguments):
        return subprocess.run([sys.executable, str(VEILLE), *map(str, arguments)], env=self.env, capture_output=True, text=True)

    def test_parcours_complet(self):
        self.assertEqual(self.lancer("relever", self.catalogue, self.suivi).returncode, 1)
        self.assertIn("2 à valider, 1 non vérifié", self.lancer("proposer", self.catalogue, self.suivi).stdout)
        self.lancer("decider", self.suivi, "A", "accepter")
        refus = self.lancer("publier", self.catalogue, self.suivi)
        self.assertNotEqual(refus.returncode, 0)
        self.assertIn("décision manquante : B", refus.stderr)
        self.assertFalse((self.suivi / "catalogue.json").exists())
        self.lancer("decider", self.suivi, "B", "refuser")
        self.assertEqual(self.lancer("publier", self.catalogue, self.suivi).returncode, 0)
        etats = {f["nom"]: f["etat"] for f in json.loads((self.suivi / "catalogue.json").read_text())}
        self.assertEqual(etats, {"A": "archivé", "B": "actif", "C": "actif"})
        self.assertEqual(json.loads(self.catalogue.read_text())[0]["etat"], "actif", "l'original reste intact")

    def test_releve_en_echec(self):
        self.env["OBSERVATOIRE"] = f"{sys.executable} -c raise(SystemExit(2))"
        self.assertEqual(self.lancer("relever", self.catalogue, self.suivi).returncode, 2)
        self.assertFalse((self.suivi / "releve.json").exists())

    def test_decision_inconnue(self):
        self.lancer("relever", self.catalogue, self.suivi)
        self.lancer("proposer", self.catalogue, self.suivi)
        self.assertNotEqual(self.lancer("decider", self.suivi, "A", "peut-être").returncode, 0)


if __name__ == "__main__":
    unittest.main()
