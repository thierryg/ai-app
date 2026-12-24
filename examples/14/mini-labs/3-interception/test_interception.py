import http.server
import importlib
import json
import os
import pathlib
import sys
import threading
import unittest
import urllib.error
import urllib.request

from langchain_openai import ChatOpenAI

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "exemples-cours"))
import recite  # noqa: E402

module = importlib.import_module(os.environ.get("MODULE", "corrige"))


def lire_etat(service: str) -> str:
    """Donne l'état d'un service."""


class Interception(unittest.TestCase):
    def setUp(self):
        adresse, self.recues = recite.modele(recite.texte("Bonjour."))
        self.journal = []
        self.serveur = module.relais(adresse.removesuffix("/v1"), self.journal)
        self.addCleanup(self.serveur.server_close)
        self.addCleanup(self.serveur.shutdown)
        self.adresse = f"http://127.0.0.1:{self.serveur.server_address[1]}/v1"

    def test_le_framework_ne_voit_rien(self):
        modele = ChatOpenAI(model="recite", base_url=self.adresse, api_key="cle-secrete", max_retries=0).bind_tools([lire_etat])
        self.assertEqual(modele.invoke("Salut").content, "Bonjour.")
        self.assertEqual(self.journal[0]["requete"], self.recues[0])                 # Transmis sans une virgule de différence.
        self.assertNotIn("cle-secrete", json.dumps(self.journal))
        resume = module.resumer(self.journal[0]["requete"])
        self.assertEqual((resume["messages"], resume["outils"], resume["caracteres"]), (["user"], ["lire_etat"], 5))
        self.assertEqual(resume["reglages"]["model"], "recite")

    def test_une_erreur_traverse(self):
        class Sature(http.server.BaseHTTPRequestHandler):
            def do_POST(self):
                self.rfile.read(int(self.headers["Content-Length"]))
                self.send_response(429)
                self.send_header("Content-Length", "21")
                self.end_headers()
                self.wfile.write(b'{"error": "patience"}')

            def log_message(self, *_):
                pass

        amont = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Sature)
        threading.Thread(target=amont.serve_forever, daemon=True).start()
        serveur = module.relais(f"http://127.0.0.1:{amont.server_address[1]}", self.journal)
        for s in (amont, serveur):
            self.addCleanup(s.server_close)
            self.addCleanup(s.shutdown)
        requete = urllib.request.Request(f"http://127.0.0.1:{serveur.server_address[1]}/v1/chat/completions", b'{"messages": []}')
        with self.assertRaises(urllib.error.HTTPError) as refus:
            urllib.request.urlopen(requete, timeout=5)
        refus.exception.close()
        self.assertEqual((refus.exception.code, self.journal[-1]["code"]), (429, 429))


if __name__ == "__main__":
    unittest.main()
