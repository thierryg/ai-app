"""Cherche cinq défauts classiques dans le pipeline de signature, sans l'exécuter."""
import os
import pathlib
import re
import unittest

import yaml

FICHIER = pathlib.Path(__file__).parent / os.environ.get("VERSION", "corrige") / ".forgejo/workflows/signer.yaml"


class Signature(unittest.TestCase):
    def setUp(self):
        self.taches = yaml.safe_load(FICHIER.read_text())["jobs"]
        self.commandes = {n: "\n".join(e["run"] for e in t["steps"]) for n, t in self.taches.items()}
        self.tout = "\n".join(self.commandes.values())

    def lignes(self, motif):
        return [ligne for ligne in self.tout.splitlines() if re.search(motif, ligne)]

    def test_aucun_secret_en_argument(self):
        self.assertNotIn("secrets.", self.tout, "un secret écrit dans « run » apparaît dans la liste des processus")

    def test_etiquette_liee_au_commit(self):
        self.assertNotIn(":latest", self.tout)

    def test_signature_et_execution_sur_l_empreinte(self):
        for ligne in self.lignes(r"cosign sign |docker run"):
            self.assertIn("@${EMPREINTE}", ligne)

    def test_aucune_inscription_dans_un_journal_public(self):
        self.assertIn("--no-default-rekor", self.tout)
        self.assertTrue(all("--signing-config" in ligne for ligne in self.lignes("cosign sign ")))

    def test_verification_avant_execution(self):
        self.assertIn("signer", self.taches["executer"]["needs"])
        commande = self.commandes["executer"]
        self.assertIn("cosign verify", commande)
        self.assertLess(commande.index("cosign verify"), commande.index("docker run"))


if __name__ == "__main__":
    unittest.main()
