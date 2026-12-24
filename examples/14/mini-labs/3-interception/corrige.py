"""Mini-lab 3 : un relais entre le framework et le modèle. Il note tout, et ne change rien."""
import http.server
import json
import threading
import urllib.error
import urllib.request

CACHES = {"authorization", "x-api-key", "api-key"}


def resumer(requete):
    """Ce qu'il faut regarder en premier dans une requête."""
    return {"messages": [m["role"] for m in requete["messages"]],
            "caracteres": sum(len(m.get("content") or "") for m in requete["messages"]),
            "outils": [o["function"]["name"] for o in requete.get("tools") or []],
            "reglages": {c: v for c, v in requete.items() if c not in ("messages", "tools")}}


def relais(amont, journal):
    """Démarre le relais. Rend le serveur : son adresse remplace celle du modèle dans le framework."""
    class Relais(http.server.BaseHTTPRequestHandler):
        def do_POST(self):
            corps = self.rfile.read(int(self.headers["Content-Length"]))
            entetes = {c: v for c, v in self.headers.items() if c.lower() not in ("host", "content-length", "accept-encoding")}
            try:
                with urllib.request.urlopen(urllib.request.Request(amont + self.path, corps, entetes), timeout=60) as r:
                    code, reponse = r.status, r.read()
            except urllib.error.HTTPError as erreur:             # Une erreur du modèle traverse le relais, telle quelle.
                code, reponse = erreur.code, erreur.read()
            journal.append({"chemin": self.path, "code": code, "requete": json.loads(corps),
                            "entetes": {c: "***" if c.lower() in CACHES else v for c, v in entetes.items()}})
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
