"""Le bureau : ce que les six versions du workflow ont en commun. Un logiciel de gestion simulé, et un modèle factice.

python3 bureau.py --port 8019

POST /dossiers              {"id", "fournisseur", "montant", "echeance"}. Avec l'en-tête Idempotency-Key, la même clé ne crée qu'un dossier.
POST /validations           {"id", …} : un dossier qui attend une personne.   GET /validations/ID
POST /corbeille             {"id", "motif"} : ce qu'une personne doit reprendre.
POST /v1/chat/completions   le modèle factice, au format OpenAI. Il lit « Montant : », « Fournisseur : », « Échéance : ».

GET  /etat                  tout ce qui a été reçu : réservé aux tests et au formateur
POST /remise                vide tout, et prépare des pannes : {"pannes": {"dossiers": 2}, "reponse": "texte rendu par le modèle"}
"""
import argparse
import http.server
import json
import re
import threading
import time


class Bureau:
    def __init__(self):
        self.verrou = threading.Lock()
        self.remise({})

    def remise(self, reglage):
        with self.verrou:
            self.pannes, self.reponse, self.lenteur = dict(reglage.get("pannes", {})), reglage.get("reponse"), reglage.get("lenteur", 0)
            self.dossiers, self.validations, self.corbeille, self.appels, self.cles = [], {}, [], [], {}

    def tomber(self, porte):
        """Vrai si cette porte doit répondre 503, encore une fois."""
        with self.verrou:
            self.appels.append(porte)
            if self.pannes.get(porte, 0) > 0:
                self.pannes[porte] -= 1
                return True
        return False

    def classer(self, dossier, cle):
        with self.verrou:
            if cle and cle in self.cles:
                return 200, self.cles[cle]
            cree = {**dossier, "numero": len(self.dossiers) + 1}
            self.dossiers.append(cree)
            if cle:
                self.cles[cle] = cree
            return 201, cree

    def lire(self, demande):
        """Le modèle factice : il extrait ce qu'il trouve, comme le ferait un vrai modèle les bons jours."""
        if self.reponse is not None:
            return self.reponse
        texte = next(m["content"] for m in reversed(demande["messages"]) if m["role"] == "user")
        texte = texte if isinstance(texte, str) else " ".join(p.get("text", "") for p in texte)
        champ = lambda motif: (m := re.search(motif, texte, re.I)) and m[1].strip()  # noqa: E731
        montant = champ(r"montant\s*:\s*([\d\s]+(?:,\d+)?)")
        genre = "facture" if re.search(r"\bfacture\b", texte, re.I) else "devis" if re.search(r"\bdevis\b", texte, re.I) else "autre"
        return json.dumps({"type": genre, "fournisseur": champ(r"fournisseur\s*:\s*([^\n]+?)(?:\s*[.\n]|$)"),
                           "montant": float(re.sub(r"\s", "", montant).replace(",", ".")) if montant else None,
                           "echeance": champ(r"échéance\s*:\s*(\d{4}-\d{2}-\d{2})")}, ensure_ascii=False)


class Gestionnaire(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    bureau = None

    def repondre(self, code, objet, genre="application/json"):
        corps = objet if isinstance(objet, bytes) else json.dumps(objet, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", genre)
        self.send_header("Content-Length", str(len(corps)))
        self.end_headers()
        self.wfile.write(corps)

    def do_GET(self):
        b = self.bureau
        if self.path == "/sante":
            return self.repondre(200, {"etat": "ok"})
        if self.path == "/v1/models":
            return self.repondre(200, {"object": "list", "data": [{"id": "factice", "object": "model", "created": 0, "owned_by": "cursus"}]})
        if self.path == "/etat":
            with b.verrou:
                return self.repondre(200, {c: getattr(b, c) for c in ("dossiers", "validations", "corbeille", "appels")})
        if (m := re.fullmatch(r"/validations/([\w-]+)", self.path)) and m[1] in b.validations:
            return self.repondre(200, b.validations[m[1]])
        self.repondre(404, {"erreur": "inconnu"})

    def do_POST(self):
        b = self.bureau
        try:
            corps = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
        except ValueError:
            return self.repondre(400, {"erreur": "JSON illisible"})
        porte = {"/dossiers": "dossiers", "/validations": "validations", "/corbeille": "corbeille", "/v1/chat/completions": "modele"}.get(self.path)
        if self.path == "/remise":
            b.remise(corps)
            return self.repondre(200, {})
        if not porte:
            return self.repondre(404, {"erreur": "inconnu"})
        if b.tomber(porte):
            return self.repondre(503, {"erreur": "indisponible, réessayez"})
        if porte == "dossiers":
            return self.repondre(*b.classer(corps, self.headers.get("Idempotency-Key")))
        if porte == "modele":
            time.sleep(b.lenteur)
            return self.modele(corps, b.lire(corps))
        with b.verrou:
            if porte == "validations":
                b.validations[corps["id"]] = corps
            else:
                b.corbeille.append(corps)
        self.repondre(201, corps)

    def modele(self, demande, texte):
        base = {"id": "factice-1", "created": int(time.time()), "model": demande.get("model", "factice")}
        usage = {"prompt_tokens": 100, "completion_tokens": 40, "total_tokens": 140}
        if not demande.get("stream"):
            return self.repondre(200, {**base, "object": "chat.completion", "usage": usage, "choices": [
                {"index": 0, "message": {"role": "assistant", "content": texte}, "finish_reason": "stop"}]})
        blocs = [{"index": 0, "delta": {"role": "assistant", "content": texte}, "finish_reason": None}, {"index": 0, "delta": {}, "finish_reason": "stop"}]
        flux = [{**base, "object": "chat.completion.chunk", "choices": [c]} for c in blocs] + [{**base, "object": "chat.completion.chunk", "choices": [], "usage": usage}]
        self.repondre(200, "".join(f"data: {json.dumps(f, ensure_ascii=False)}\n\n" for f in flux).encode() + b"data: [DONE]\n\n", "text/event-stream")

    def log_message(self, *_):
        pass


def servir(port=0, hote="127.0.0.1"):
    """Rend (serveur, bureau). Le serveur tourne déjà."""
    bureau = Bureau()
    serveur = http.server.ThreadingHTTPServer((hote, port), type("G", (Gestionnaire,), {"bureau": bureau}))
    serveur.daemon_threads = True
    threading.Thread(target=serveur.serve_forever, daemon=True).start()
    return serveur, bureau


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--port", type=int, default=8019)
    a.add_argument("--hote", default="127.0.0.1")
    o = a.parse_args()
    print(f"bureau prêt sur le port {servir(o.port, o.hote)[0].server_port}", flush=True)
    threading.Event().wait()
