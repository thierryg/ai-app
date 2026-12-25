"""La veille du fil rouge : elle relève la santé des services, apprend leurs habitudes, regroupe, cherche la cause, et propose un geste.

    JETON_AGENT=… JETON_VEILLE=… PORT=8166 python3 service.py

GET  /incidents, /sante
POST /evenements    {"changement" ou "alerte", "service"}    jeton de la veille : une livraison, une alerte de Prometheus…

La boucle est fermée : le modèle du chapitre 26 prévoit, ce service relie et propose, celui du chapitre 29 décide avec une personne.
La veille n'exécute rien. Elle n'a d'ailleurs aucun droit pour le faire.
"""
import hmac
import json
import os
import pathlib
import sys
import threading
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from veilleur import SEMAINE, Erreur, Veilleur

ICI = pathlib.Path(__file__).resolve().parent
MUET = 3                                                           # Trois relevés sans réponse : ici, un seuil fixe suffit, même sans aucune habitude.


def appeler(url, corps=None, jeton="", delai=5):
    entetes = {"Content-Type": "application/json", "Authorization": f"Bearer {jeton}"}
    donnees = None if corps is None else json.dumps(corps).encode()
    with urllib.request.urlopen(urllib.request.Request(url, donnees, entetes), timeout=delai) as r:
        return json.load(r)


class Veille:
    def __init__(self, topologie, sources, journal, jeton="", horloge=time.time):
        self.v, self.sources, self.journal, self.jeton, self.horloge = Veilleur(topologie), sources, pathlib.Path(journal), jeton, horloge
        self.verrou, self.echecs, self.faites = threading.Lock(), {}, set()
        self.relire()

    def relire(self):
        """L'habitude demande des semaines. Sans journal, chaque redémarrage rendrait la veille aveugle."""
        if not self.journal.exists():
            return
        limite = self.horloge() - (self.v.r["memoire"] + 1) * SEMAINE
        lignes = self.journal.read_text(encoding="utf-8").splitlines()
        for l in lignes:
            try:
                f = json.loads(l)
                if f["t"] >= limite:
                    self.faites.add(tuple(f["proposition"])) if "proposition" in f else self.v.traiter(l)
            except (ValueError, KeyError, Erreur):                 # La dernière ligne peut être coupée. Une mesure perdue ne change pas une habitude.
                continue

    def recevoir(self, **f):
        f["t"] = max(int(self.horloge()), self.v.t)                # Une horloge que l'on recule ne doit pas arrêter la veille.
        self.v.traiter(json.dumps(f))
        self.noter(f)

    def noter(self, f):
        with self.journal.open("a", encoding="utf-8") as j:
            j.write(json.dumps(f, ensure_ascii=False) + "\n")

    def relever(self):
        """Une question à chaque service. Le réseau d'abord, sans tenir le verrou ; les faits ensuite."""
        releves = {}
        for service, url in self.sources["sante"].items():
            debut = time.monotonic()
            try:
                appeler(url)
                releves[service] = (time.monotonic() - debut) * 1000
            except (OSError, ValueError):
                releves[service] = None
        with self.verrou:
            for service, ms in releves.items():
                self.echecs[service] = 0 if ms is not None else self.echecs.get(service, 0) + 1
                if ms is not None:
                    self.recevoir(mesure="latence", service=service, v=round(ms, 2))
                elif self.echecs[service] >= MUET:
                    self.recevoir(alerte="muet", service=service)

    def prevoir(self, demandes):
        """Le modèle du chapitre 26 voit venir la panne. Une prévision est une alerte comme une autre : elle se regroupe et se discute."""
        try:
            reponses = appeler(self.sources["previsions"], {"demandes": demandes})["previsions"]
        except (OSError, ValueError, KeyError):
            return
        with self.verrou:
            for r in reponses:
                service = self.sources["disques"].get(r.get("disque"))
                if service and r.get("alerte"):
                    self.recevoir(alerte="saturation prévue", service=service)

    def proposer(self):
        """Chaque geste est proposé une fois par incident. C'est le service de remédiation, et une personne, qui décident."""
        with self.verrou:
            incidents = self.v.bilan(None)[0]["incidents"]
        for i in incidents:
            a = i["action"]
            cle = (i["debut"], a.get("outil"), a.get("cible"))
            if not i["ouvert"] or "raison" in a or cle in self.faites:
                continue
            cause = i["causes"][0]
            pourquoi = f"{a['runbook']}. Pour : {' ; '.join(cause['pour'])}. Contre : {' ; '.join(cause['contre']) or 'rien'}."
            try:
                reponse = appeler(self.sources["remediation"], {"outil": a["outil"], "cible": a["cible"], "pourquoi": pourquoi}, self.jeton)
            except urllib.error.HTTPError as e:                    # Un refus est une réponse : on n'insiste pas.
                reponse = {"etat": "refusee", "raison": f"HTTP {e.code}"}
            except (OSError, ValueError):
                continue                                           # Injoignable : on réessaiera au prochain tour.
            with self.verrou:
                self.faites.add(cle)
                self.noter({"proposition": cle, "t": self.v.t, "reponse": reponse})

    def tour(self, demandes=()):
        self.relever()
        if demandes:
            self.prevoir(demandes)
        self.proposer()


class Portier(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    timeout = 10

    def rendre(self, statut, objet):
        corps = json.dumps(objet, ensure_ascii=False).encode()
        self.send_response(statut)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(corps)))
        self.end_headers()
        self.wfile.write(corps)

    def do_GET(self):  # noqa: N802
        veille = self.server.veille
        if self.path == "/sante":
            return self.rendre(200, {"sante": "ok"})
        if self.path == "/incidents":
            with veille.verrou:
                return self.rendre(200, veille.v.bilan(None)[0])
        return self.rendre(404, {"erreur": "adresse inconnue"})

    def do_POST(self):  # noqa: N802
        taille = self.headers.get("Content-Length", "")
        if not taille.isdigit() or int(taille) > 10000:
            self.close_connection = True
            return self.rendre(413, {"erreur": "taille absente ou trop grande"})
        texte = self.rfile.read(int(taille))
        if not hmac.compare_digest(self.headers.get("Authorization", "").encode(), f"Bearer {self.server.jeton}".encode()):
            return self.rendre(401, {"erreur": "jeton absent ou faux"})   # Qui invente des alertes finit par faire redémarrer des services.
        if self.path != "/evenements":
            return self.rendre(404, {"erreur": "adresse inconnue"})
        try:
            o = json.loads(texte)
            genre = next(g for g in ("alerte", "changement") if g in o)
            with self.server.veille.verrou:
                self.server.veille.recevoir(**{genre: o[genre], "service": o.get("service")})
            return self.rendre(200, {"recu": True})
        except Erreur as e:
            return self.rendre(400, {"erreur": str(e)})
        except (ValueError, TypeError, StopIteration):
            return self.rendre(400, {"erreur": "attendu : alerte ou changement, et service"})

    def log_message(self, *_):
        pass


def creer(veille, jeton, port=0, adresse="127.0.0.1"):
    s = ThreadingHTTPServer((adresse, port), Portier)
    s.veille, s.jeton = veille, jeton
    return s


def main():
    agent, jeton = os.environ.get("JETON_AGENT", ""), os.environ.get("JETON_VEILLE", "")
    if not agent or not jeton or agent == jeton:
        sys.exit("JETON_AGENT et JETON_VEILLE sont obligatoires, et différents")
    lire = lambda n: json.loads(pathlib.Path(os.environ.get(n.upper(), ICI / f"{n}.json")).read_text(encoding="utf-8"))
    veille = Veille(lire("topologie"), lire("sources"), os.environ.get("JOURNAL", "veille.journal"), agent)
    serveur = creer(veille, jeton, int(os.environ.get("PORT", "8166")), os.environ.get("ADRESSE", "127.0.0.1"))
    threading.Thread(target=serveur.serve_forever, daemon=True).start()
    demandes = pathlib.Path(os.environ.get("DEMANDES", "demandes.jsonl"))     # Déposé par le collecteur de mesures disque.
    while True:
        veille.tour([json.loads(l) for l in demandes.read_text(encoding="utf-8").splitlines() if l] if demandes.exists() else [])
        time.sleep(float(os.environ.get("PERIODE", "300")))


if __name__ == "__main__":
    main()
