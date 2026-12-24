"""La commande de la CI, de bout en bout, avec les réponses enregistrées : elle accepte, elle refuse, elle avoue une panne."""
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest

ICI = pathlib.Path(__file__).resolve().parent


def qualite(reference, candidat, **environnement):
    with tempfile.TemporaryDirectory() as dossier:
        rapport = pathlib.Path(dossier) / "rapport.md"
        r = subprocess.run([sys.executable, str(ICI / "qualite.py"), "--reference", reference, "--candidat", candidat, "--rapport", str(rapport)],
                           text=True, capture_output=True, timeout=120, env=os.environ | environnement)
        return r.returncode, rapport.read_text("utf-8") if rapport.exists() else "", r.stderr


class Qualite(unittest.TestCase):
    def test_une_version_contre_elle_meme(self):
        code, rapport, erreurs = qualite("v1", "v1")
        lignes = rapport.splitlines()
        self.assertIn("+0.0% à +0.0% | accepté", lignes[4], rapport + erreurs)
        self.assertIn("cas critiques en échec : agent-question-1", lignes[5])      # La version en service avait déjà ce défaut.
        self.assertEqual(code, 3)

    def test_meme_moyenne_et_pourtant_refusee(self):
        code, rapport, erreurs = qualite("v1", "v2")
        self.assertEqual(code, 3, rapport + erreurs)
        self.assertEqual(rapport.count("56.7%"), 2)
        self.assertIn("agent-question-3", rapport)

    def test_un_segment_s_effondre(self):
        code, rapport, erreurs = qualite("v3", "v2")
        self.assertEqual(code, 3, rapport + erreurs)
        self.assertIn("en baisse : réparation en chaîne", rapport)

    def test_une_panne_n_est_pas_un_feu_vert(self):
        code, rapport, erreurs = qualite("v1", "v2", ATTENTE_MS="1", BARRIERE=f"{sys.executable} -c 'import sys; sys.exit(\"arretee\")'")
        self.assertEqual((code, rapport), (1, ""))
        self.assertIn("évaluation impossible", erreurs)


if __name__ == "__main__":
    unittest.main()
