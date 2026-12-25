"""Le cycle entier, dans un espace neuf : entraîner, promouvoir, dériver, réentraîner, revenir, refaire à l'identique."""
import json
import os
import pathlib
import shutil
import subprocess
import tempfile
import unittest

import yaml

ICI = pathlib.Path(__file__).resolve().parent


class Cycle(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        racine = pathlib.Path(tempfile.mkdtemp())
        cls.addClassCleanup(shutil.rmtree, racine)
        cls.d, cls.ailleurs = racine / "atelier", racine / "ailleurs"
        cls.d.mkdir()
        cls.ok(str(ICI / "preparer-espace.sh"))
        cls.ok("dvc", "repro", "-q")
        cls.ok("git", "add", ".")
        cls.ok("git", "commit", "-qm", "Premier modèle")

    @classmethod
    def lancer(cls, *mots, ou=None):
        return subprocess.run(mots, cwd=ou or cls.d, capture_output=True, text=True, env={**os.environ, "PYTHONWARNINGS": "ignore"})

    @classmethod
    def ok(cls, *mots, **k):
        r = cls.lancer(*mots, **k)
        assert r.returncode == 0, f"{mots}\n{r.stdout}\n{r.stderr}"
        return r.stdout

    def refuse(self, attendu, *mots):
        r = self.lancer(*mots)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn(attendu, r.stdout + r.stderr)

    def registre(self, *mots):
        return ("python3", "registre.py", *mots)

    def servi(self, environnement="prod"):
        return json.loads((self.d / f"service/{environnement}/modele.json").read_text())["version"]

    def test_le_cycle(self):
        mesures = json.loads((self.d / "sorties/mesures.json").read_text())
        self.assertEqual((mesures["verdict"], mesures["fautes"]), ("accepté", []))
        self.assertLess(mesures["ecart_export"], 1e-12)
        self.assertLess(mesures["modele"]["cout"], mesures["regle"]["cout"])
        premier = mesures["version"]

        # Rien n'entre au registre sans Git, rien ne saute une étape, rien n'arrive en production sans un nom.
        (self.d / "brouillon.py").write_text("x = 1\n")
        self.refuse("ne sont pas dans Git", *self.registre("enregistrer"))
        (self.d / "brouillon.py").unlink()
        self.ok(*self.registre("enregistrer"))
        self.refuse("rien à promouvoir", *self.registre("promouvoir", "prod", "--par", "alice"))
        self.ok(*self.registre("promouvoir", "preprod"))
        self.refuse("porte un nom", *self.registre("promouvoir", "prod"))
        self.ok(*self.registre("promouvoir", "prod", "--par", "alice"))
        self.assertEqual(self.servi(), premier)
        self.refuse("il faut un précédent", *self.registre("retour", "--par", "alice"))

        # Quatre mondes, quatre décisions.
        for monde, decision, code in (("normal", "rien", 0), ("fraction", "réparer la mesure", 1), ("vidange", "enquêter", 1), ("sans_purge", "réentraîner", 1)):
            with self.subTest(monde):
                r = self.lancer("python3", "surveiller.py", "--jour", "335", "--monde", monde)
                self.assertEqual((r.returncode, r.stdout.splitlines()[-1]), (code, f"décision : {decision}"), r.stderr)
                if decision != "réentraîner":
                    self.refuse("rien à réentraîner", "python3", "reentrainer.py")
        constat = json.loads((self.d / "sorties/surveillance.json").read_text())
        self.assertEqual(constat["roles_oublies"], ["journaux"])
        self.assertLess(max(constat["service"]["psi"].values()), 0.25)
        # Le même changement, vu plus tôt. La moyenne est encore belle, un rôle est déjà perdu.
        r = self.lancer("python3", "surveiller.py", "--jour", "307", "--monde", "sans_purge")
        self.assertIn("rappel 0.97", r.stdout)
        self.assertIn("décision : réentraîner", r.stdout)
        # Trop peu d'exemples du nouveau monde : la barrière refuse, et tout revient en place.
        self.lancer("python3", "surveiller.py", "--jour", "312", "--monde", "sans_purge")
        self.refuse("rôle journaux : rappel 0.00", "python3", "reentrainer.py")
        self.assertEqual(self.ok("git", "status", "--short"), "")
        self.assertEqual(json.loads((self.d / "sorties/modele.json").read_text())["version"], premier)
        self.lancer("python3", "surveiller.py", "--jour", "335", "--monde", "sans_purge")
        self.refuse("trop tôt", "python3", "reentrainer.py", "--derniere-promotion", "330")

        # Le programme prépare, une personne décide.
        self.ok("python3", "reentrainer.py")
        self.assertEqual(self.servi(), premier, "un réentraînement ne touche jamais la production")
        self.assertNotEqual(self.servi("preprod"), premier)
        self.assertIn("champion 32175", self.ok(*self.registre("promouvoir", "prod", "--par", "alice")))
        second = self.servi()
        self.assertEqual(second, self.servi("preprod"))
        self.ok("python3", "surveiller.py", "--jour", "360", "--monde", "sans_purge")
        self.ok(*self.registre("retour", "--par", "bob"))
        self.assertEqual(self.servi(), premier)

        # Refaire à l'identique, depuis Git seul : aucun fichier de données n'est copié.
        ailleurs = self.ailleurs / "clone"
        self.ok("git", "clone", "-q", ".", str(ailleurs))
        self.ok("dvc", "repro", "-q", ou=ailleurs)
        self.assertEqual(json.loads((ailleurs / "sorties/modele.json").read_text())["version"], second)
        # Seul le fichier skops change : il contient l'heure et des adresses de mémoire. Le modèle, lui, est le même.
        def empreintes(dossier):
            verrou = yaml.safe_load((dossier / "dvc.lock").read_text())["stages"]
            return {o["path"]: o["md5"] for e in verrou.values() for o in e["outs"]}
        a, b = empreintes(self.d), empreintes(ailleurs)
        self.assertEqual({k for k in a if a[k] != b[k]}, {"sorties/modele.skops"})

    def test_des_donnees_impossibles_arretent_tout(self):
        copie = self.ailleurs / "fraction"
        self.ok("git", "clone", "-q", ".", str(copie))
        p = copie / "params.yaml"
        p.write_text(p.read_text().replace("monde: normal", "monde: fraction").replace("bascule: 300", "bascule: 100"))
        r = self.lancer("dvc", "repro", ou=copie)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("données refusées", r.stdout + r.stderr)


if __name__ == "__main__":
    unittest.main()
