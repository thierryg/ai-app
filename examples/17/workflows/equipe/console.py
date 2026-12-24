"""La console du superviseur : une page, une enquête à la fois, et l'état de chaque tâche tel que l'agent le donne.

    AGENTS='["http://127.0.0.1:8120"]' JETON=… CONSIGNES=… LLM_BASE_URL=… python3 console.py 8119
"""
import http.server
import json
import os
import pathlib
import sys
import threading
import time
import uuid

ICI = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, os.environ.get("SOLUTION_PYTHON", str(ICI / "../../solution/python3")))
import equipe  # noqa: E402

ENQUETES, VERROU = {}, threading.Lock()


class Enquete(equipe.Superviseur):
    """Le superviseur de l'atelier. Il note en plus chaque réponse des agents, pour la page."""

    def __init__(self, demande):
        super().__init__(demande)
        self.taches, self.resultat, self.debut, self.duree = {}, None, time.monotonic(), None

    def appeler(self, url, methode, params):
        r = super().appeler(url, methode, params)
        tache = r.get("task", r)
        with self.verrou:
            t = self.taches.setdefault(tache["id"], {"id": tache["id"], "agent": url, "service": None})
            if methode == "SendMessage":
                t["service"] = params["message"]["parts"][0]["data"]["service"]
            t["etat"] = tache["status"]["state"].removeprefix("TASK_STATE_")
        return r

    def travailler(self):
        try:
            self.resultat = self.conduire()
        except Exception as e:                                   # Un fil qui meurt en silence laisserait la page attendre pour toujours.
            self.resultat = {"etat": "echec", "reponse": f"la console a échoué : {type(e).__name__}", "rapports": {}, "manquants": {}, "suivi": self.suivi, "jetons": self.jetons, "premiere": None}
        self.duree = round(time.monotonic() - self.debut, 1)

    def annuler(self):
        self.fin = time.monotonic()                              # Le délai est écoulé, maintenant : le superviseur annule lui-même chaque tâche.

    def vue(self):
        with self.verrou:
            return {"taches": list(self.taches.values()), "duree": self.duree or round(time.monotonic() - self.debut, 1), "resultat": self.resultat}


def equipe_presente():
    vus = []
    for base in json.loads(os.environ["AGENTS"]):
        try:
            a = equipe.decouvrir(base)
            vus.append({"adresse": a["url"], "nom": a["nom"], "services": a["services"]})
        except Exception as e:
            vus.append({"adresse": base, "nom": None, "services": [], "raison": str(e) if isinstance(e, equipe.Refus) else "injoignable"})
    return vus


class Console(http.server.BaseHTTPRequestHandler):
    protocol_version, timeout = "HTTP/1.1", 30

    def rendre(self, statut, contenu, genre="application/json"):
        octets = contenu if isinstance(contenu, bytes) else json.dumps(contenu, ensure_ascii=False).encode()
        self.send_response(statut)
        for nom, valeur in {"Content-Type": genre, "Content-Length": str(len(octets)), "Connection": "close", "Cache-Control": "no-store",
                            "Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; connect-src 'self'"}.items():
            self.send_header(nom, valeur)
        self.end_headers()
        self.wfile.write(octets)
        self.close_connection = True

    def do_GET(self):
        if self.path == "/":
            return self.rendre(200, (ICI / "page.html").read_bytes(), "text/html; charset=utf-8")
        if self.path == "/equipe":
            return self.rendre(200, equipe_presente())
        enquete = ENQUETES.get(self.path.removeprefix("/enquetes/"))
        self.rendre(200, enquete.vue()) if enquete else self.rendre(404, {"erreur": "inconnue"})

    def do_POST(self):
        if self.headers.get("Content-Type") != "application/json":            # Un formulaire posé sur un autre site ne peut pas envoyer ce type.
            return self.rendre(415, {"erreur": "JSON attendu"})
        longueur = self.headers.get("Content-Length") or ""
        if not longueur.isdecimal() or int(longueur) > 10_000:
            return self.rendre(413, {"erreur": "trop long"})
        try:
            corps = json.loads(self.rfile.read(int(longueur)) or b"{}")
            demande = str(corps.get("demande", ""))[:500]
        except (ValueError, AttributeError):
            return self.rendre(400, {"erreur": "JSON illisible"})
        if self.path == "/enquetes":
            with VERROU:
                if any(e.resultat is None for e in ENQUETES.values()):
                    return self.rendre(409, {"erreur": "une enquête est déjà en cours"})
                for vieille in list(ENQUETES)[:-9]:
                    del ENQUETES[vieille]
                id_, enquete = str(uuid.uuid4()), Enquete({"demande": demande, "delai": float(os.environ.get("DELAI", 180))})
                ENQUETES[id_] = enquete
            threading.Thread(target=enquete.travailler, daemon=True).start()
            return self.rendre(202, {"id": id_})
        enquete = ENQUETES.get(self.path.removeprefix("/enquetes/").removesuffix("/annuler"))
        if not enquete or not self.path.endswith("/annuler"):
            return self.rendre(404, {"erreur": "inconnue"})
        enquete.annuler()
        self.rendre(202, {})

    def log_message(self, *_):
        pass


if __name__ == "__main__":
    http.server.ThreadingHTTPServer((os.environ.get("ADRESSE", "127.0.0.1"), int(sys.argv[1])), Console).serve_forever()
