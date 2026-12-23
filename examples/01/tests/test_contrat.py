"""Contrat commun aux sept clients. SOLUTION désigne le dossier de l'implémentation."""
import http.server
import json
import os
import shlex
import subprocess
import threading
import unittest

SOLUTION = os.environ["SOLUTION"]
COMMANDE = shlex.split(subprocess.run(["make", "-s", "commande"], cwd=SOLUTION, text=True,
                                      capture_output=True, check=True).stdout)


def executer(*arguments, **environnement):
    variables = {**os.environ, "LLM_API_KEY": "", "LLM_MODEL": "faux-llm-1",
                 "LLM_REASONING_EFFORT": "", **environnement}
    return subprocess.run([*COMMANDE, *arguments], cwd=SOLUTION, text=True, capture_output=True,
                          timeout=60, env=variables)


class ServeurFixe:
    """Serveur qui renvoie toujours la même réponse et retient la requête reçue."""

    def __init__(self, code, corps):
        recu = self.recu = {}

        class Gestionnaire(http.server.BaseHTTPRequestHandler):
            def do_POST(self):
                recu["entetes"] = dict(self.headers)
                recu["corps"] = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                recu["chemin"] = self.path
                self.send_response(code)
                self.send_header("Content-Length", str(len(corps)))
                self.end_headers()
                self.wfile.write(corps)

            def log_message(self, *_):
                pass

        self.serveur = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Gestionnaire)

    def __enter__(self):
        threading.Thread(target=self.serveur.serve_forever, daemon=True).start()
        self.base = f"http://127.0.0.1:{self.serveur.server_port}/v1"
        return self

    def __exit__(self, *_):
        self.serveur.shutdown()
        self.serveur.server_close()


VALIDE = json.dumps({"choices": [{"message": {"content": "ok"}}],
                     "usage": {"prompt_tokens": 1, "completion_tokens": 1}}).encode()


class Contrat(unittest.TestCase):
    def verifier_echec(self, retour, code):
        self.assertEqual(retour.returncode, code, retour.stderr)
        self.assertEqual(retour.stdout, "")
        self.assertTrue(retour.stderr.startswith("erreur : "), retour.stderr)

    def test_reponse_et_jetons(self):
        retour = executer("Bonjour le monde")
        self.assertEqual((retour.returncode, retour.stdout), (0, "Écho : Bonjour le monde\n"))
        self.assertEqual(retour.stderr, "jetons : 3 en entrée, 5 en sortie\n")

    def test_texte_difficile(self):
        question = "L'« été » à 25 % ?\n\"ligne\" \\ 日本 🐧"
        self.assertEqual(executer(question).stdout, f"Écho : {question}\n")

    def test_requete_envoyee(self):
        with ServeurFixe(200, VALIDE) as serveur:
            executer("x", LLM_BASE_URL=serveur.base, LLM_API_KEY="cle-de-test", LLM_MODEL="modele-a")
        entetes = {nom.lower(): valeur for nom, valeur in serveur.recu["entetes"].items()}
        self.assertEqual(serveur.recu["chemin"], "/v1/chat/completions")
        self.assertEqual(entetes["authorization"], "Bearer cle-de-test")
        self.assertTrue(entetes["content-type"].startswith("application/json"))
        self.assertEqual(serveur.recu["corps"],
                         {"model": "modele-a", "messages": [{"role": "user", "content": "x"}]})

    def test_sans_cle_pas_d_autorisation(self):
        with ServeurFixe(200, VALIDE) as serveur:
            executer("x", LLM_BASE_URL=serveur.base)
        self.assertNotIn("authorization", {nom.lower() for nom in serveur.recu["entetes"]})

    def test_effort_de_raisonnement(self):
        with ServeurFixe(200, VALIDE) as serveur:
            executer("x", LLM_BASE_URL=serveur.base, LLM_REASONING_EFFORT="none")
        self.assertEqual(serveur.recu["corps"]["reasoning_effort"], "none")

    def test_usage(self):
        self.verifier_echec(executer(), 2)
        self.verifier_echec(executer("a", "b"), 2)
        self.verifier_echec(executer("a", LLM_BASE_URL=""), 2)

    def test_serveur_absent(self):
        self.verifier_echec(executer("x", LLM_BASE_URL="http://127.0.0.1:9/v1"), 3)

    def test_erreurs_http(self):
        for code in (401, 429, 500):
            with self.subTest(code=code), ServeurFixe(code, b"{}") as serveur:
                retour = executer("x", LLM_BASE_URL=serveur.base)
                self.verifier_echec(retour, 4)
                self.assertIn(str(code), retour.stderr)

    def test_reponses_invalides(self):
        for corps in (b"", b"{", b"[]", b'{"choices": []}', b'{"choices": [{"message": {"content": null}}]}'):
            with self.subTest(corps=corps), ServeurFixe(200, corps) as serveur:
                self.verifier_echec(executer("x", LLM_BASE_URL=serveur.base), 5)

    def test_cle_jamais_affichee(self):
        with ServeurFixe(401, b"{}") as serveur:
            retour = executer("x", LLM_BASE_URL=serveur.base, LLM_API_KEY="cle-tres-secrete")
        self.assertNotIn("cle-tres-secrete", retour.stdout + retour.stderr)


if __name__ == "__main__":
    unittest.main()
