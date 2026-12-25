"""Un fournisseur de modèle, simulé : il recopie la phrase la plus proche de la question. Rapide, gratuit, toujours pareil.

    PORT=8164 python3 fournisseur.py

Il obéit à trois consignes, reconnues dans le prompt : citer entre crochets, répondre en une phrase, écrire ABSENT.
GET /humeur?mode=maj change son comportement sans changer son nom, comme le ferait une mise à jour chez un vrai fournisseur.
"""
import json
import os
import re
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

MODES = {"normal", "maj", "renomme"}
mots = lambda t: set(re.findall(r"\w{4,}", t.lower()))


def repondre(systeme, message, mode):
    passages = re.findall(r"^\[([^\]]+)\] (.*)$", message, re.M)
    question = mots(message.rsplit("Question : ", 1)[1])
    phrases = [(len(mots(p) & question), -i, nom, p) for i, (nom, texte) in enumerate(passages) for p in re.split(r"(?<=[.!?]) +", texte)[1:]]
    note, _, nom, phrase = max(phrases, default=(0, 0, "", ""))
    if "ABSENT" in systeme and note < 2:
        return "ABSENT"
    if "une phrase" not in systeme:
        phrase = "Bonjour ! Merci pour votre question. Voici ce que dit la documentation : " + dict(passages)[nom] + " N'hésitez pas à revenir vers nous si besoin !"
    if mode == "maj":                                              # Plus bavard, et plus distrait : une citation sur deux disparaît.
        phrase = "Bien sûr ! " + phrase
        if len(message) % 2:
            return phrase
    return phrase + (f" [{nom}]" if "crochets" in systeme else "")


class Service(BaseHTTPRequestHandler):
    def rendre(self, code, objet):
        brut = json.dumps(objet, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(brut)))
        self.end_headers()
        self.wfile.write(brut)

    def do_GET(self):
        u = urllib.parse.urlparse(self.path)
        mode = urllib.parse.parse_qs(u.query).get("mode", [""])[0]
        if u.path != "/humeur" or mode not in MODES:
            return self.rendre(404, {"error": "inconnu"})
        self.server.mode = mode
        self.rendre(200, {"mode": mode})

    def do_POST(self):
        d = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        systeme, message = [m["content"] for m in d["messages"]]
        texte = repondre(systeme, message, self.server.mode)
        modele = d["model"] + ("-2026-12" if self.server.mode == "renomme" else "")
        compter = lambda t: len(re.findall(r"\w+|[^\w\s]", t))     # Un ordre de grandeur, pas un vrai compteur de jetons.
        self.rendre(200, {"model": modele, "choices": [{"index": 0, "message": {"role": "assistant", "content": texte}, "finish_reason": "stop"}],
                          "usage": {"prompt_tokens": compter(systeme + message), "completion_tokens": compter(texte)}})

    def log_message(self, *a):
        pass


def creer(port=0):
    s = ThreadingHTTPServer((os.environ.get("ADRESSE", "127.0.0.1"), port), Service)
    s.mode = "normal"
    return s


if __name__ == "__main__":
    creer(int(os.environ.get("PORT", "8164"))).serve_forever()
