"""Relie l'API du fil rouge à la barrière du chapitre 21. La barrière pose {"question", "essai"} ; l'API attend une clé d'idempotence.

    API_URL=http://127.0.0.1:8000 python3 pont.py       écoute sur le port 8136
"""
import hashlib
import http.server
import json
import os
import time
import urllib.error
import urllib.request

PASSAGE = os.environ.get("PASSAGE") or str(time.time_ns())      # Une évaluation, un passage. Sans lui, l'API rendrait ses réponses d'hier.


def cle(question, essai, passage=PASSAGE):
    return "eval-" + hashlib.sha256(f"{passage}\n{essai}\n{question}".encode()).hexdigest()[:32]


def traduire(texte):
    """Sépare la réponse de ses sources : on note ce que l'assistant affirme, pas ce qu'il recopie."""
    reponse, _, sources = texte.partition("\n\nSources :\n")
    return {"reponse": reponse, "citations": [s.removeprefix("- ").split(" : « ")[0] for s in sources.splitlines() if s.startswith("- ")], "appels": []}


def demander(base, question, essai, passage=PASSAGE):
    requete = urllib.request.Request(base + "/v1/questions", json.dumps({"question": question}).encode(),
                                     {"Content-Type": "application/json", "Idempotency-Key": cle(question, essai, passage)})
    with urllib.request.urlopen(requete, timeout=300) as r:
        return traduire(json.load(r)["reponse"])


class Pont(http.server.BaseHTTPRequestHandler):
    def do_POST(self):
        try:
            demande = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            code, rendu = 200, demander(self.server.base, demande["question"], demande.get("essai", 1))
        except urllib.error.HTTPError as erreur:                 # Le code passe tel quel : la barrière sait lequel réessayer.
            code, rendu = erreur.code, {"erreur": "refus de l'API"}
        except (OSError, KeyError, ValueError, TypeError) as erreur:
            code, rendu = 503, {"erreur": str(erreur)}
        corps = json.dumps(rendu, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(corps)))
        self.end_headers()
        self.wfile.write(corps)

    def log_message(self, *_):
        pass


def servir(base, port=0):
    serveur = http.server.ThreadingHTTPServer(("127.0.0.1", port), Pont)
    serveur.base = base
    return serveur


if __name__ == "__main__":
    serveur = servir(os.environ.get("API_URL", "http://127.0.0.1:8000"), int(os.environ.get("PORT", 8136)))
    print(f"pont prêt, port {serveur.server_address[1]}", flush=True)
    serveur.serve_forever()
