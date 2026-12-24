"""Un petit dépôt de démonstration, construit pour chaque test : un système, un risque, une preuve qui se joue."""
import contextlib
import datetime
import io
import json
import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import porte  # noqa: E402

JOUR = datetime.date(2026, 12, 25)


class Porte(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.racine = pathlib.Path(t.name)
        self.dossier = self.racine / "dossier"
        self.dossier.mkdir()
        self.systeme = {"nom": "Assistant", "finalite": "Répondre aux questions sur les congés.", "role": "déployeur", "classe": "transparence",
                        "justification": "Il parle à des personnes et ne décide rien.", "responsable": "Awa Diallo", "donnees_personnelles": False,
                        "prochaine_revue": "2027-06-30", "surveille": ["consigne.txt"]}
        self.risque = {"id": "R1", "systeme": "Assistant", "gravite": 2, "controle": "Citer la note", "preuve": "test_preuve.py", "reste": "Une note périmée",
                       "accepte_par": "Awa Diallo", "etat": "réduit"}
        (self.racine / "consigne.txt").write_text("Cite tes sources.")
        self.preuve("self.assertTrue(True)")
        self.ecrire()

    def preuve(self, corps):
        (self.racine / "test_preuve.py").write_text(f"import unittest\n\n\nclass T(unittest.TestCase):\n    def test(self):\n        {corps}\n")

    def ecrire(self):
        (self.dossier / "registre.json").write_text(json.dumps([self.systeme]))
        (self.dossier / "risques.json").write_text(json.dumps([self.risque]))

    def verifier(self):
        with contextlib.redirect_stdout(io.StringIO()):
            return porte.verifier(self.dossier, self.racine, JOUR)

    def signer(self, nom="Assistant"):
        with contextlib.redirect_stdout(io.StringIO()):
            return porte.signer(self.dossier, self.racine, JOUR, nom, "Awa Diallo")

    def test_sans_signature_puis_avec(self):
        self.assertIn("personne n'a signé", self.verifier()[0])
        self.assertEqual(self.signer(), [])
        self.assertEqual(self.verifier(), [])

    def test_ce_qui_fait_tomber_la_signature(self):
        self.signer()
        (self.racine / "consigne.txt").write_text("Réponds vite.")
        self.assertIn("a changé depuis la relecture de Awa Diallo", self.verifier()[0])
        self.signer()
        self.risque["reste"] = "Rien"
        self.ecrire()
        self.assertIn("a changé", self.verifier()[0])

    def test_une_preuve_rouge_ferme_et_ne_se_signe_pas(self):
        self.signer()
        self.preuve("self.fail()")
        self.assertIn("en échec", self.verifier()[0])
        self.assertIn("en échec", self.signer()[0])

    def test_une_preuve_injouable_ferme_aussi(self):
        self.preuve("import module_qui_n_existe_pas")
        self.assertIn("il manque module_qui_n_existe_pas", self.verifier()[0])

    def test_revue_depassee_sans_aucun_changement(self):
        self.signer()
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertIn("revue dépassée", porte.verifier(self.dossier, self.racine, datetime.date(2027, 7, 1))[0])

    def test_refus_de_signer(self):
        self.assertIn("absent du registre", self.signer("Autre")[0])
        self.systeme["surveille"] = ["parti.txt"]
        self.ecrire()
        self.assertIn("introuvable", self.signer()[0])
        self.systeme["surveille"] = []
        self.ecrire()
        self.assertIn("ne voudrait rien dire", self.signer()[0])


if __name__ == "__main__":
    unittest.main()
