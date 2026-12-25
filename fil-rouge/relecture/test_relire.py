import pathlib
import subprocess
import tempfile
import unittest
from unittest import mock

import relecteur
import relire

RACINE = pathlib.Path(__file__).resolve().parents[2]


class Relire(unittest.TestCase):
    def test_la_copie_est_fidele(self):
        self.assertEqual((RACINE / "examples/31/solution/python3/relecteur.py").read_text(encoding="utf-8"), pathlib.Path(relecteur.__file__).read_text(encoding="utf-8"))

    def test_les_consignes_disent_vrai(self):
        texte = pathlib.Path(__file__).with_name("AGENTS.md").read_text(encoding="utf-8")
        for chemin in ("remediation/superviseur.py", "veille/veilleur.py", "relecture/relecteur.py"):
            self.assertIn(chemin, texte)
            self.assertTrue((RACINE / "fil-rouge" / chemin).exists(), chemin)

    def test_une_branche(self):
        with tempfile.TemporaryDirectory() as d:
            git = lambda *a: subprocess.run(["git", "-c", "user.name=essai", "-c", "user.email=essai@example.org", *a], cwd=d, check=True, capture_output=True)
            ecrire = lambda nom, texte: pathlib.Path(d, nom).write_text(texte, encoding="utf-8")
            git("init", "-q", "-b", "main")
            ecrire("a.py", "x = 1\n")
            git("add", "."), git("commit", "-qm", "départ")
            git("checkout", "-qb", "travail")
            ecrire("a.py", "x = 2\napi_key = 'abcdefgh1234'\n")
            git("commit", "-qam", "essai")
            git("checkout", "-q", "main")
            ecrire("b.py", "y = 1\n")                          # Arrivé sur main entre-temps : ce n'est pas à relire ici.
            git("add", "."), git("commit", "-qm", "autre"), git("checkout", "-q", "travail")
            conseil = {"ligne": 1, "citation": "x = 2", "probleme": "x a changé", "scenario": "x vaut 2", "gravite": "bloquant"}
            with mock.patch.object(relecteur, "demander", return_value=([conseil], None)) as demande:
                b = relire.relire("main", d)
        self.assertEqual([a.args[1] for a in demande.call_args_list], ["a.py"])
        self.assertTrue(relire.bloque(b))                      # À cause du secret, pas de l'avis du modèle.
        b["remarques"] = [r for r in b["remarques"] if r["source"] == "modele"]
        self.assertFalse(relire.bloque(b))
        self.assertIn("a.py:1  x a changé", relire.rediger(b))
        self.assertTrue(relire.bloque({"remarques": [], "non_relus": [{"fichier": "a.py", "raison": "HTTP 500"}]}))


if __name__ == "__main__":
    unittest.main()
