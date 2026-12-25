"""Le service de prévision du fil rouge : le calcul du chapitre 26, derrière HTTP.

    MODELE=modele.json PORT=8162 python3 service.py

POST /previsions   {"demandes": [...]}    une réponse par demande, dans le même ordre
GET  /sante, /pret, /metrics
"""
import bisect
import collections
import json
import os
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from prevoir import NOMS, PSI_ALERTE, SEUIL, Refus, charger, lire, probabilite, psi, variables

LOT, TAILLE, MEMOIRE = 1000, 4 * 1024 * 1024, 3000


class Service:
    """Le modèle, et ce qu'il faut pour savoir s'il vit encore dans le monde qu'il a appris."""

    def __init__(self, modele):
        self.modele, self.verrou = modele, threading.Lock()
        self.compteurs, self.refus = collections.Counter(), collections.Counter()
        self.recentes = collections.deque(maxlen=MEMOIRE)       # La dérive se mesure sur les dernières demandes, pas depuis toujours.

    def une(self, demande):
        try:
            disque, role, capacite, m = lire(json.dumps(demande))
        except Refus as r:
            with self.verrou:
                self.refus[str(r)] += 1
            return {"refus": str(r)}
        x = variables(role, capacite, m)
        p = probabilite(self.modele, x)
        alerte = p >= self.modele["seuil"]
        with self.verrou:
            self.compteurs["acceptees"] += 1
            self.compteurs["alertes"] += alerte
            self.recentes.append(x[:6])
        return {"disque": disque, "probabilite": p, "alerte": alerte, "regle": x[NOMS.index("projection")] >= SEUIL, "version": self.modele["version"]}

    def metriques(self):
        with self.verrou:
            recentes, compteurs, refus = list(self.recentes), dict(self.compteurs), dict(self.refus)
        lignes = [f'prevision_modele_info{{version="{self.modele["version"]}"}} 1', f"prevision_demandes_total {compteurs.get('acceptees', 0)}",
                  f"prevision_alertes_total {compteurs.get('alertes', 0)}"]
        lignes += [f'prevision_refus_total{{raison="{r}"}} {n}' for r, n in sorted(refus.items())]
        if len(recentes) >= 200:
            for nom, r in self.modele["reference"].items():
                compte = [0] * len(r["parts"])
                for x in recentes:
                    compte[bisect.bisect_left(r["bornes"], x[NOMS.index(nom)])] += 1
                lignes.append(f'prevision_psi{{variable="{nom}"}} {psi(r["parts"], compte):.4f}')
        return "\n".join([*lignes, f"prevision_psi_seuil {PSI_ALERTE}", ""])


class Portier(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    timeout = 10

    def rendre(self, statut, objet, genre="application/json"):
        corps = objet.encode() if isinstance(objet, str) else json.dumps(objet, ensure_ascii=False).encode()
        self.send_response(statut)
        for cle, valeur in (("Content-Type", genre), ("Content-Length", str(len(corps))), ("X-Version", self.server.service.modele["version"])):
            self.send_header(cle, valeur)
        self.end_headers()
        self.wfile.write(corps)

    def do_GET(self):  # noqa: N802
        if self.path in ("/sante", "/pret"):        # Le modèle est chargé avant l'écoute : vivant veut dire prêt.
            self.rendre(200, {"etat": "ok", "modele": self.server.service.modele["version"]})
        elif self.path == "/metrics":
            self.rendre(200, self.server.service.metriques(), "text/plain; version=0.0.4")
        else:
            self.rendre(404, {"erreur": "chemin inconnu"})

    def do_POST(self):  # noqa: N802
        try:
            taille = int(self.headers.get("Content-Length", ""))
        except ValueError:
            taille = -1
        if not 0 <= taille <= TAILLE:
            self.close_connection = True             # Le corps n'est pas lu : cette connexion ne peut plus servir.
            return self.rendre(413 if taille > TAILLE else 411, {"erreur": "taille absente ou trop grande"})
        corps = self.rfile.read(taille)
        if self.path != "/previsions":
            return self.rendre(404, {"erreur": "chemin inconnu"})
        try:
            demandes = json.loads(corps)["demandes"]
            assert isinstance(demandes, list) and len(demandes) <= LOT
        except (ValueError, KeyError, TypeError, AssertionError, RecursionError):
            return self.rendre(400, {"erreur": f"attendu : {{\"demandes\": [...]}}, {LOT} au plus"})
        self.rendre(200, {"previsions": [self.server.service.une(d) for d in demandes]})

    def log_message(self, *_):
        pass


def serveur(modele, hote="127.0.0.1", port=0):
    s = ThreadingHTTPServer((hote, port), Portier)
    s.daemon_threads, s.service = True, Service(modele)
    return s


if __name__ == "__main__":
    try:
        le_modele = charger(os.environ.get("MODELE", "modele.json"))
    except (OSError, ValueError, KeyError, TypeError) as erreur:
        sys.exit(f"modèle refusé : {erreur}")
    s = serveur(le_modele, os.environ.get("ADRESSE", "127.0.0.1"), int(os.environ.get("PORT", "8162")))
    print(f"modèle {le_modele['version']}, http://{s.server_address[0]}:{s.server_port}", file=sys.stderr, flush=True)
    s.serve_forever()
