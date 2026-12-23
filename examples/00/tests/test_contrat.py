"""Tests communs à tous les langages. Variables fournies par scripts/tester_exemples.py :
SOLUTION (dossier de l'implémentation) et LLM_BASE_URL (faux serveur LLM)."""
import os
import subprocess
import unittest


def executer(question, **environnement):
    return subprocess.run(["make", "-s", "executer"], cwd=os.environ["SOLUTION"], text=True,
                          capture_output=True, timeout=30,
                          env={**os.environ, "QUESTION": question, **environnement})


class Contrat(unittest.TestCase):
    def test_reponse_affichee(self):
        self.assertEqual(executer("Bonjour").stdout, "Écho : Bonjour\n")

    def test_accents_et_guillemets(self):
        question = "Où est l'« été » ? \"ici\""
        self.assertEqual(executer(question).stdout, f"Écho : {question}\n")

    def test_serveur_absent(self):
        retour = executer("Bonjour", LLM_BASE_URL="http://127.0.0.1:9/v1")
        self.assertNotEqual(retour.returncode, 0)
        self.assertEqual(retour.stdout, "")


if __name__ == "__main__":
    unittest.main()
