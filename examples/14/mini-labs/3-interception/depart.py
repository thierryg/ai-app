"""Mini-lab 3 : un relais entre le framework et le modèle. Il note tout, et ne change rien."""
import http.server
import json
import threading
import urllib.error
import urllib.request

CACHES = {"authorization", "x-api-key", "api-key"}


def resumer(requete):
    """Ce qu'il faut regarder en premier : rôles des messages, caractères, noms des outils, réglages (tout le reste)."""
    raise NotImplementedError                                    # À FAIRE


def relais(amont, journal):
    """Démarre le relais. Rend le serveur : son adresse remplace celle du modèle dans le framework."""
    class Relais(http.server.BaseHTTPRequestHandler):
        def do_POST(self):
            corps = self.rfile.read(int(self.headers["Content-Length"]))
            entetes = {c: v for c, v in self.headers.items() if c.lower() not in ("host", "content-length", "accept-encoding")}
            # À FAIRE : envoyer le corps et les en-têtes à amont + self.path, avec urllib.
            #   Une erreur du modèle (HTTPError) se transmet avec son code.
            # À FAIRE : ajouter au journal le chemin, le code, la requête et les en-têtes. Masquer ceux de CACHES.
            code, reponse = 501, b"{}"
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(reponse)))
            self.end_headers()
            self.wfile.write(reponse)

        def log_message(self, *_):
            pass

    serveur = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Relais)
    threading.Thread(target=serveur.serve_forever, daemon=True).start()
    return serveur
