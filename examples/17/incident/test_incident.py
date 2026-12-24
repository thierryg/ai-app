import pathlib
import subprocess
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import renvois  # noqa: E402
import renvois_corrige  # noqa: E402

DEMANDE = {"messageId": "m-1", "contextId": "c-1", "texte": "L'accueil est lent."}


class Incident(unittest.TestCase):
    def test_la_panne(self):
        b = renvois.Bureau(40)
        b.confier("api", DEMANDE)
        self.assertEqual(len(b.journal), 40)
        self.assertEqual({t["etat"] for t in b.journal[:-1]}, {"COMPLETED"}, "aucune alerte : chaque tâche a l'air réussie")
        self.assertEqual((len({t["id"] for t in b.journal}), len({t["contextId"] for t in b.journal})), (40, 1), "seul le contexte trahit la boucle")

    def test_la_correction(self):
        b = renvois_corrige.BureauCorrige(40)
        fin = b.confier("api", DEMANDE)
        self.assertEqual((len(b.journal), fin["etat"]), (2, "INPUT_REQUIRED"))
        self.assertIn("api → base", fin["question"])

    def test_les_programmes(self):
        for nom, attendu in (("renvois.py", "40 tâches, 60000 jetons, 0 échec"), ("renvois_corrige.py", "2 tâches, 3000 jetons, état : INPUT_REQUIRED")):
            r = subprocess.run([sys.executable, nom], cwd=pathlib.Path(__file__).parent, text=True, capture_output=True, timeout=30)
            self.assertIn(attendu, r.stdout, r.stderr)


if __name__ == "__main__":
    unittest.main()
