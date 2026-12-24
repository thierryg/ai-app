"""La page d'accord. Une mission est un fil du graphe : elle vit dans SQLite, pas dans ce programme."""
import http.server
import json
import os
import pathlib
import sys
import threading
import uuid

import graphe
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.types import Command

ICI = pathlib.Path(__file__).parent
REGLES, BASE = json.load(open(sys.argv[1], encoding="utf-8")), sys.argv[2]
FILS, VERROU = {}, threading.Lock()


def avancer(mission, entree):
    """Fait avancer une mission dans son propre fil d'exécution, jusqu'à sa fin ou jusqu'à une demande d'accord."""
    with SqliteSaver.from_conn_string(BASE) as memoire:
        graphe.construire(REGLES, memoire).invoke(entree, graphe.reglage(mission))


def lancer(mission, entree):
    FILS[mission] = threading.Thread(target=avancer, args=(mission, entree), daemon=True)
    FILS[mission].start()


def occupee(mission):
    return mission in FILS and FILS[mission].is_alive()


def missions():
    with SqliteSaver.from_conn_string(BASE) as memoire:
        application = graphe.construire(REGLES, memoire)
        connues = dict.fromkeys(c.config["configurable"]["thread_id"] for c in memoire.list(None))
        return [graphe.lire(application, m) | {"active": occupee(m)} for m in connues]


def reprendre():
    """Toute mission ni finie, ni active, ni en attente d'une personne a été coupée. On la continue."""
    for m in missions():
        if m["suivant"] and not m["attente"] and not m["active"]:
            print(f"reprise de {m['mission']}, nœud {m['suivant'][0]}", flush=True)
            lancer(m["mission"], None)


class Gestionnaire(http.server.BaseHTTPRequestHandler):
    def rendre(self, code, objet, genre="application/json; charset=utf-8"):
        octets = objet if isinstance(objet, bytes) else json.dumps(objet, ensure_ascii=False).encode()
        self.send_response(code)
        for nom, valeur in (("Content-Type", genre), ("Content-Length", str(len(octets))),
                            ("Content-Security-Policy", "default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; connect-src 'self'")):
            self.send_header(nom, valeur)
        self.end_headers()
        self.wfile.write(octets)

    def do_GET(self):
        if self.path == "/":
            return self.rendre(200, (ICI / "page.html").read_bytes(), "text/html; charset=utf-8")
        if self.path == "/missions":
            return self.rendre(200, missions())
        if self.path in ("/taches", "/monde"):
            return self.rendre(200, graphe.metier.http(graphe.metier.OUTILS + self.path))
        self.rendre(200 if self.path == "/sante" else 404, {})

    def do_POST(self):
        corps = json.loads(self.rfile.read(min(int(self.headers.get("Content-Length") or 0), 5000)) or b"{}")
        if self.path == "/panne":                                # Le bouton « couper » : aucune politesse, aucun ménage.
            os._exit(1)
        with VERROU:                                             # Deux clics ne valent pas deux accords.
            if self.path == "/missions":
                if any(occupee(m) for m in FILS):
                    return self.rendre(409, {"erreur": "une mission est en cours"})
                tache = graphe.metier.http(graphe.metier.OUTILS + "/monde", {"tache": corps["tache"]})["demande"]
                mission = uuid.uuid4().hex[:8]
                lancer(mission, graphe.depart(tache, REGLES["consigne"]))
                return self.rendre(202, {"mission": mission})
            if self.path == "/accord":
                en_attente = {m["mission"] for m in missions() if m["attente"] and not m["active"]}
                if corps.get("mission") not in en_attente:
                    return self.rendre(409, {"erreur": "cette mission n'attend personne"})
                lancer(corps["mission"], Command(resume=corps.get("accord") is True))
                return self.rendre(202, {})
            if self.path == "/reprise":                          # Après une panne du modèle, par exemple.
                reprendre()
                return self.rendre(202, {})
        self.rendre(404, {})

    def log_message(self, *_):
        pass


if __name__ == "__main__":
    reprendre()
    http.server.ThreadingHTTPServer(("", 8000), Gestionnaire).serve_forever()
