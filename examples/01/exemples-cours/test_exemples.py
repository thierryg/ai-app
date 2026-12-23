"""Exécute chaque exemple du cours et vérifie sa sortie."""
import hashlib
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer

ICI = pathlib.Path(__file__).parent


def lancer(nom, *arguments, **environnement):
    commande = ["sh"] if nom.endswith(".sh") else [sys.executable]
    return subprocess.run([*commande, str(ICI / nom), *arguments], text=True, capture_output=True, timeout=30,
                          env={**os.environ, **environnement})


class Exemples(unittest.TestCase):
    def test_01(self):
        objet = json.loads(lancer("01_appel.sh").stdout)
        self.assertEqual(objet["choices"][0]["message"]["content"], "Écho : Bonjour")

    def test_02(self):
        self.assertEqual(lancer("02_appel_minimal.py").stdout, "Écho : Bonjour\njetons utilisés : 4\n")

    def test_03(self):
        sortie = lancer("03_isolation.py").stdout
        self.assertIn(f"uid {os.getuid()}", sortie)
        self.assertIn("espace de PID   : pid:[", sortie)

    def test_04(self):
        retour = lancer("04_configuration.py", LLM_API_KEY="valeur-secrete")
        self.assertEqual(retour.returncode, 0)
        self.assertNotIn("valeur-secrete", retour.stdout + retour.stderr)
        retour = lancer("04_configuration.py", LLM_API_KEY="")
        self.assertEqual((retour.returncode, retour.stderr), (1, "configuration incomplète : LLM_API_KEY\n"))

    def test_05(self):
        with tempfile.TemporaryDirectory() as dossier:
            fichier, verrou = pathlib.Path(dossier, "lib.txt"), pathlib.Path(dossier, "verrou.txt")
            fichier.write_text("version 1")
            verrou.write_text(f"{hashlib.sha256(b'version 1').hexdigest()}  lib.txt\n")
            self.assertEqual(lancer("05_verrou.py", str(verrou)).stdout, "conforme\n")
            fichier.write_text("version 2")
            self.assertEqual(lancer("05_verrou.py", str(verrou)).stdout, "modifié   lib.txt\n")
            fichier.unlink()
            self.assertEqual(lancer("05_verrou.py", str(verrou)).returncode, 1)

    def test_06(self):
        class Pret(BaseHTTPRequestHandler):
            def do_GET(self):
                self.send_response(200 if time.monotonic() > ouverture else 503)
                self.send_header("Content-Length", "0")
                self.end_headers()

            def log_message(self, *_):
                pass
        ouverture = time.monotonic() + 0.6
        serveur = HTTPServer(("127.0.0.1", 0), Pret)
        threading.Thread(target=serveur.serve_forever, daemon=True).start()
        try:
            retour = lancer("06_attendre.py", f"http://127.0.0.1:{serveur.server_port}/")
        finally:
            serveur.shutdown()
            serveur.server_close()
        self.assertRegex(retour.stdout, r"prêt après [2-9] essai")
        retour = lancer("06_attendre.py", "http://127.0.0.1:9/", "0.5")
        self.assertEqual(retour.returncode, 1)
        self.assertIn("ne répond pas", retour.stderr)


if __name__ == "__main__":
    unittest.main()
