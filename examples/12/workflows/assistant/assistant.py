"""L'assistant : une page, une API, et la solution de l'atelier derrière. Il ne garde rien et ne connaît aucun droit."""
import http.server
import json
import pathlib
import threading

import rag

PAGE = (pathlib.Path(__file__).parent / "page.html").read_bytes()
PLACES = threading.BoundedSemaphore(4)          # Au-delà, on refuse tout de suite : attendre ferait croire à une panne.


class Gestionnaire(http.server.BaseHTTPRequestHandler):
    timeout = 10

    def repondre(self, code, octets, genre="application/json; charset=utf-8"):
        self.send_response(code)
        for nom, valeur in (("Content-Type", genre), ("Content-Length", str(len(octets))),
                            ("Content-Security-Policy", "default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; connect-src 'self'")):
            self.send_header(nom, valeur)
        self.end_headers()
        self.wfile.write(octets)

    def json(self, code, objet):
        self.repondre(code, json.dumps(objet, ensure_ascii=False).encode())

    def do_GET(self):
        if self.path == "/sante":
            return self.json(200, {"etat": "ok"})
        if self.path == "/":
            return self.repondre(200, PAGE, "text/html; charset=utf-8")
        self.json(404, {"erreur": "route inconnue"})

    def do_POST(self):
        jeton = (self.headers.get("Authorization") or "").removeprefix("Bearer ").strip()
        longueur = self.headers.get("Content-Length", "")
        if self.path != "/questions" or not longueur.isdecimal() or int(longueur) > 10_000:
            self.close_connection = True
            return self.json(400, {"erreur": "requête refusée"})
        try:
            demande = json.loads(self.rfile.read(int(longueur)))
            question, historique = demande["question"].strip(), [str(q)[:500] for q in demande.get("historique", [])][-3:]
        except (AttributeError, KeyError, TypeError, ValueError):
            return self.json(400, {"erreur": "demande invalide"})
        if not jeton or not 1 <= len(question) <= 500:
            return self.json(401 if not jeton else 400, {"erreur": "jeton absent, ou question hors limites"})
        if not PLACES.acquire(blocking=False):
            return self.json(503, {"erreur": "trop de demandes, réessayez dans un instant"})
        try:
            self.json(200, rag.traiter({"question": question, "historique": historique}, jeton))
        except rag.Panne as panne:
            print("panne :", panne, flush=True)         # Le détail reste ici, la personne reçoit une phrase claire.
            self.json(503, {"erreur": "assistant indisponible, les documents restent consultables"})
        finally:
            PLACES.release()

    def log_message(self, *_):
        pass


if __name__ == "__main__":
    http.server.ThreadingHTTPServer(("", 8000), Gestionnaire).serve_forever()
