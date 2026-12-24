"""Avec le vrai SDK officiel d'avant la révision 2026-07-28 : la panne d'abord, la correction ensuite."""
import base64
import hashlib
import hmac
import json
import os
import pathlib
import socket
import subprocess
import sys
import time
import unittest

ICI = pathlib.Path(__file__).resolve().parent
RECENT, CORRIGE = ICI / "../solution/python3/serveur.py", ICI / "serveur_deux_epoques.py"
ENV = os.environ | {"DONNEES": str(ICI / "../donnees"), "SECRET_ETAT": "e", "SECRET_JETONS": "j", "RESSOURCE": "http://s.test/mcp", "EMETTEUR": "http://j.test"}


def b64(o):
    return base64.urlsafe_b64encode(o).rstrip(b"=").decode()


def jeton():
    t = b64(b'{"alg":"HS256"}') + "." + b64(json.dumps({"iss": "http://j.test", "aud": "http://s.test/mcp", "sub": "alice", "scope": "lire", "exp": time.time() + 60}).encode())
    return t + "." + b64(hmac.new(b"j", t.encode(), hashlib.sha256).digest())


class Incident(unittest.TestCase):
    def client(self, *commande, **env):
        r = subprocess.run([sys.executable, str(ICI / "client_ancien.py"), *commande], env=ENV | env, capture_output=True, text=True, timeout=60)
        return r.returncode, r.stdout, r.stderr

    def par_http(self, fichier):
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            port = s.getsockname()[1]
        p = subprocess.Popen([sys.executable, str(fichier), "http", str(port)], env=ENV, stderr=subprocess.PIPE, text=True)
        try:
            for _ in range(200):
                try:
                    socket.create_connection(("127.0.0.1", port), 1).close()
                    break
                except OSError:
                    time.sleep(0.05)
            return *self.client(MCP_URL=f"http://127.0.0.1:{port}/mcp", MCP_JETON=jeton())[:2], port
        finally:
            p.kill()
            self.journal = p.communicate()[1]

    def test_la_panne_en_http_cache_sa_cause(self):
        code, sortie, _ = self.par_http(RECENT)
        self.assertEqual(code, 1)
        self.assertIn("400 Bad Request", sortie)
        self.assertNotIn("2026-07-28", sortie)                               # Le serveur l'avait pourtant écrit dans le corps.
        self.assertIn('"audit": "initialize"', self.journal)

    def test_la_panne_en_stdio_s_explique(self):
        code, sortie, _ = self.client(sys.executable, str(RECENT))
        self.assertEqual(code, 1)
        self.assertIn("ce serveur parle : 2026-07-28", sortie)

    def test_corrige(self):
        for code, sortie in (self.par_http(CORRIGE)[:2], self.client(sys.executable, str(CORRIGE))[:2]):
            self.assertEqual(code, 0, sortie)
            self.assertIn("version : 2025-11-25", sortie)
            self.assertIn("orion : arrêté", sortie)


if __name__ == "__main__":
    unittest.main()
