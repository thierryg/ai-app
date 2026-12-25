"""Sert le modèle d'origine et l'adaptateur, avec un seul exemplaire des poids en mémoire.

    PORT=8163 python3 servir.py sobre

POST /v1/chat/completions, avec "model": "origine" ou "triage" : l'adaptateur est débranché ou branché, question par question.
"""
import contextlib
import json
import os
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from commun import SORTIES, charger, generer

VERROU = threading.Lock()                                          # Un adaptateur est branché ou non pour tout le modèle : une question à la fois.
MAXIMUM = 256


def service(modele, jetons):
    class Gestion(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path == "/v1/models":
                self.repondre(200, {"object": "list", "data": [{"id": n, "object": "model"} for n in ("origine", "triage")]})
            else:
                self.repondre(200 if self.path == "/sante" else 404, {})

        def do_POST(self):
            try:
                d = json.loads(self.rfile.read(min(int(self.headers["Content-Length"]), 1_000_000)))
                nom, messages, maximum = d["model"], d["messages"], min(int(d.get("max_tokens") or 60), MAXIMUM)
                assert self.path == "/v1/chat/completions" and nom in ("origine", "triage") and messages and all(isinstance(m["content"], str) and m["role"] in ("system", "user", "assistant") for m in messages)
            except (AssertionError, KeyError, TypeError, ValueError):
                return self.repondre(400, {"error": {"message": "demande refusée"}})
            with VERROU, modele.disable_adapter() if nom == "origine" else contextlib.nullcontext():
                (texte,), lus, _ = generer(modele, jetons, [messages], maximum)
            self.repondre(200, {"object": "chat.completion", "model": nom, "choices": [{"index": 0, "message": {"role": "assistant", "content": texte}, "finish_reason": "stop"}],
                                "usage": {"prompt_tokens": int(lus), "completion_tokens": len(jetons(texte)["input_ids"])}})

        def repondre(self, code, corps):
            octets = json.dumps(corps, ensure_ascii=False).encode()
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(octets)))
            self.end_headers()
            self.wfile.write(octets)

        def log_message(self, *_):
            pass

    return Gestion


if __name__ == "__main__":
    modele, jetons = charger(str(SORTIES / sys.argv[1]))
    port = int(os.environ.get("PORT", 8163))
    print(f"prêt, http://{os.environ.get('HOTE', '127.0.0.1')}:{port}", flush=True)
    ThreadingHTTPServer((os.environ.get("HOTE", "127.0.0.1"), port), service(modele, jetons)).serve_forever()
