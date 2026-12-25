"""Le cycle entier, avec le fournisseur simulé : sceller, évaluer, refuser, accuser, livrer, surveiller, revenir, moissonner."""
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest

ICI = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(ICI))
import fournisseur  # noqa: E402


class Cycle(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.d = pathlib.Path(d.name)
        self.espace = self.d / "espace"
        self.espace.mkdir()
        self.s = fournisseur.creer()
        threading.Thread(target=self.s.serve_forever, daemon=True).start()
        self.addCleanup(self.s.server_close)
        self.addCleanup(self.s.shutdown)

    def outil(self, nom, *arguments, code=0):
        r = subprocess.run([sys.executable, str(ICI / f"{nom}.py"), *map(str, arguments)], capture_output=True, text=True,
                           env=os.environ | {"ESPACE": str(self.espace), "LLM_BASE_URL": f"http://127.0.0.1:{self.s.server_port}/v1"})
        self.assertEqual(r.returncode, code, r.stdout + r.stderr)
        return r.stdout + r.stderr

    def variante(self, **fichiers):
        dossier = self.d / "variante"
        shutil.copytree(ICI / "application", dossier, dirs_exist_ok=True)
        for nom, texte in fichiers.items():
            (dossier / nom.replace("_", ".")).write_text(texte, encoding="utf-8")
        return self.outil("sceller", dossier, "essai")

    def test_cycle(self):
        # Sceller deux fois la même chose ne crée rien.
        a = self.outil("sceller", ICI / "application", "départ").split()[0]
        self.assertIn("rien n'a changé", self.outil("sceller", ICI / "application", "départ"))
        self.assertIn("22 justes sur 32", self.outil("evaluer", a))
        self.outil("sentinelle", "--memoriser")

        # Un prompt plus aimable, moins bon.
        s = self.variante(prompt_txt="Vous êtes chaleureux. Aidez la personne avec les passages fournis.\n")
        poli = s.split()[0]
        self.assertIn("change : prompt", s)
        self.outil("evaluer", poli)
        self.assertIn("cas critique perdu : q01", self.outil("barriere", a, poli, code=1))
        self.assertIn("refusée par la barrière", self.outil("piloter", poli, code=1))
        arret = self.outil("piloter", poli, "--sans-barriere", code=1)      # Le canari est le second filet.
        self.assertIn("retour arrière", arret)
        self.assertIsNone(json.loads((self.espace / "etat.json").read_text())["canari"])

        # Deux pièces changent. Une seule est coupable.
        index = (ICI / "application/index.jsonl").read_text(encoding="utf-8").splitlines(True)
        s = self.variante(index_jsonl="".join(l for i, l in enumerate(index, 1) if i % 3), parametres_json='{"temperature": 0, "max_tokens": 120, "passages": 4}')
        self.assertIn("change : parametres, index", s)
        self.assertIn("à examiner d'abord : index", self.outil("accuser", a, s.split()[0]))

        # Une bonne version suit le chemin complet, puis revient.
        b = self.variante(parametres_json='{"temperature": 0, "max_tokens": 160, "passages": 3}').split()[0]
        self.outil("evaluer", b)
        self.assertIn("autorisée", self.outil("barriere", a, b))
        self.assertIn(f"100 %  {b} est en service", self.outil("piloter", b))
        self.assertEqual(json.loads((self.espace / "etat.json").read_text())["precedente"], a)
        self.assertIn(b, self.outil("tableau"))

        # Le fournisseur change, sans rien dire, puis en changeant de nom.
        self.assertIn("20 rejeux : 0 réponses différentes, 0 noms", self.outil("sentinelle"))
        self.s.mode = "maj"
        self.assertRegex(self.outil("sentinelle", code=1), r"1\d réponses différentes, 0 noms")
        self.s.mode = "renomme"
        self.assertIn("20 noms de modèle différents", self.outil("sentinelle", code=1))
        self.s.mode = "normal"

        # Des avis deviennent des cas, sans donnée personnelle, et sans doublon.
        journal = self.espace / "journal.jsonl"
        e = json.loads(journal.read_text(encoding="utf-8").splitlines()[-1])
        with journal.open("a", encoding="utf-8") as f:
            for i, q in enumerate(("Qui remplace l'écran cassé de zoe@exemple.fr ?", "qui remplace l'écran cassé de zoe@exemple.fr", "Combien de caractères doit compter un mot de passe ?")):
                f.write(json.dumps(e | {"trace": f"x{i}", "question": q}, ensure_ascii=False) + "\n")
        avis = self.d / "avis.jsonl"
        avis.write_text("".join(json.dumps({"retour": f"x{i}", "avis": "mauvais"}) + "\n" for i in range(3)))
        s = self.outil("moissonner", avis)
        self.assertIn('"plaintes": 2', s)
        self.assertIn("[retiré]", s)
        self.assertIn("1 questions à compléter", s)
        self.assertNotIn("zoe@", s)

    def test_examens_differents(self):
        from barriere import raisons
        e = {"notes": {"q01": True}, "jetons": 10, "pannes": 0}
        self.assertEqual(raisons(e, e | {"notes": {"q02": True}}), ["les deux versions n'ont pas passé le même examen"])
        self.assertEqual(raisons(e, e | {"pannes": 1}), ["1 pannes pendant l'examen : à refaire"])
        self.assertEqual(raisons(e, e | {"jetons": 13}), ["1.30 fois plus de jetons"])


if __name__ == "__main__":
    unittest.main()
