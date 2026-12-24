"""Service d'encodage : textes en vecteurs, et notes de pertinence. Le seul conteneur qui charge les modèles."""
import http.server
import json
import threading

import torch
from sentence_transformers import CrossEncoder, SentenceTransformer

MODELE = SentenceTransformer("/modeles/bge-m3", device="cpu")
JUGE = CrossEncoder("/modeles/bge-reranker-v2-m3", device="cpu", max_length=512)
VERROU = threading.Lock()               # Un calcul à la fois : deux en même temps se gêneraient.


def encoder(corps):
    return {"vecteurs": MODELE.encode(corps["textes"], batch_size=8, normalize_embeddings=True).tolist()}


def reclasser(corps):
    return {"notes": JUGE.predict([(corps["question"], t) for t in corps["textes"]]).tolist()}


class Gestionnaire(http.server.BaseHTTPRequestHandler):
    def repondre(self, code, corps):
        octets = json.dumps(corps).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(octets)))
        self.end_headers()
        self.wfile.write(octets)

    def do_GET(self):
        self.repondre(200 if self.path == "/sante" else 404, {})

    def do_POST(self):
        travail = {"/encoder": encoder, "/reclasser": reclasser}.get(self.path)
        if not travail:
            return self.repondre(404, {"erreur": "route inconnue"})
        try:
            corps = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            with VERROU, torch.inference_mode():
                resultat = travail(corps)
        except (KeyError, TypeError, ValueError):
            return self.repondre(400, {"erreur": "requête invalide"})
        self.repondre(200, resultat)

    def log_message(self, *_):
        pass                            # Les textes restent hors des journaux.


http.server.ThreadingHTTPServer(("", 8000), Gestionnaire).serve_forever()
