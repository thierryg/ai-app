"""L'agent de remédiation du fil rouge : il reçoit une proposition, le superviseur décide, et tout est vérifié après coup.

    JETON_AGENT=… JETON_ASTREINTE=… PORT=8165 python3 service.py              # à blanc : rien n'est exécuté
    … A_BLANC=non python3 service.py                                          # pour de vrai

POST /propositions      {"outil", "cible", "pourquoi"}     jeton de l'agent
POST /accords/NUMERO    {"oui": true, "par": "inès"}       jeton de l'astreinte
POST /arret             {"par", "motif"}                   jeton de l'astreinte
POST /reprise           {"par"}                            jeton de l'astreinte, et une autre personne
GET  /etat, /sante
"""
import hmac
import json
import os
import pathlib
import re
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from superviseur import Superviseur

ICI = pathlib.Path(__file__).resolve().parent
CIBLE = re.compile(r"[a-z0-9][a-z0-9-]{0,62}")                     # Ne peut pas commencer par « - » : ce serait une option de la commande.


class Refus(Exception):
    pass


class Remediation:
    def __init__(self, politique, commandes, journal, a_blanc=True, delai=60):
        self.s, self.commandes, self.a_blanc, self.delai = Superviseur(politique, journal), commandes, a_blanc, delai
        self.verrou = threading.Lock()                             # Une seule action à la fois. Deux réparations simultanées se gênent.

    def ordre(self, **o):
        r = self.s.traiter(json.dumps(o | {"t": int(time.time())}))
        if "erreur" in r:
            raise Refus(r["erreur"])
        return r

    def lancer(self, outil, cible):
        if self.a_blanc:
            return True
        try:                                                       # Une liste, jamais une ligne pour le shell.
            return subprocess.run([m.replace("{cible}", cible) for m in self.commandes[outil]], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=self.delai).returncode == 0
        except (OSError, subprocess.TimeoutExpired):
            return False

    def executer(self, numero):
        """Agir, vérifier, et défaire si la vérification échoue."""
        a = self.s.actions[numero - 1]
        ok = self.lancer(a["outil"], a["cible"])
        self.ordre(resultat=numero, ok=ok)
        sain = ok and (a["outil"] == "arreter" or self.lancer("verifier", a["cible"]))
        defait = None
        if ok and not sain:
            for g in self.ordre(annuler=a["mission"])["gestes"]:
                if g["outil"] != a["outil"]:                       # Redémarrer encore ne défait rien : on laisse une personne regarder.
                    defait = self.lancer(g["outil"], g["cible"])
                    self.ordre(annulee=g["numero"], ok=defait)
        if self.s.missions[a["mission"]]["etat"] == "ouverte":
            self.ordre(fermer=a["mission"], reussie=sain)
        return {"numero": numero, "etat": "reussie" if sain else "ratee", "defait": defait, "a_blanc": self.a_blanc}

    def proposer(self, p):
        if not isinstance(p, dict) or not all(isinstance(p.get(c), str) and p[c] for c in ("outil", "cible", "pourquoi")) or not CIBLE.fullmatch(p["cible"]):
            raise Refus("proposition invalide")
        with self.verrou:
            nom = f"p-{len(self.s.missions) + 1}"
            self.ordre(ouvrir=nom, agent="remediation")
            r = self.ordre(agir=nom, outil=p["outil"], cible=p["cible"], arguments=p["pourquoi"][:500])
            if r["verdict"] == "faire":
                return self.executer(r["numero"])
            if r["verdict"] == "refuser":
                self.ordre(fermer=nom, reussie=False)
            return {"numero": r["numero"], "etat": "attente" if r["verdict"] == "demander" else "refusee", "raison": r["raison"]}

    def accorder(self, numero, oui, par):
        with self.verrou:
            verdict = self.ordre(accord=numero, oui=oui, par=par)["verdict"]
            if verdict == "faire":
                return self.executer(numero)
            self.ordre(fermer=self.s.actions[numero - 1]["mission"], reussie=False)
            return {"numero": numero, "etat": "refusee", "raison": f"par {par}"}

    def arreter(self, par, motif):
        with self.verrou:                                          # Attend la fin de l'action en cours : `delai` secondes au plus.
            return self.ordre(arreter=par, motif=motif)

    def reprendre(self, par):
        with self.verrou:
            return self.ordre(reprendre=par)

    def etat(self):
        with self.verrou:
            attente = [{"numero": i, "outil": a["outil"], "cible": a["cible"]} for i, a in enumerate(self.s.actions, 1) if a["etat"] == "attente"]
            return {"arret": self.s.arret, "agents": self.s.agents, "attente": attente, "a_blanc": self.a_blanc}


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

    def do_GET(self):
        if self.path == "/sante":
            return self.rendre(200, {"sante": "ok"})
        return self.rendre(200, self.server.r.etat()) if self.path == "/etat" else self.rendre(404, {"erreur": "adresse inconnue"})

    def do_POST(self):
        taille = self.headers.get("Content-Length", "")
        if not taille.isdigit() or int(taille) > 10000:
            self.close_connection = True
            return self.rendre(413, {"erreur": "taille absente ou trop grande"})
        texte, r = self.rfile.read(int(taille)), self.server.r
        qui = "agent" if self.path == "/propositions" else "astreinte"
        if not hmac.compare_digest(self.headers.get("Authorization", "").encode(), f"Bearer {self.server.jetons[qui]}".encode()):
            return self.rendre(401, {"erreur": "jeton absent ou faux"})
        try:
            o = json.loads(texte)
            if self.path == "/propositions":
                return self.rendre(200, r.proposer(o))
            if m := re.fullmatch(r"/accords/([0-9]{1,9})", self.path):
                return self.rendre(200, r.accorder(int(m[1]), o["oui"], o["par"]))
            if self.path == "/arret":
                return self.rendre(200, r.arreter(o["par"], o["motif"]))
            if self.path == "/reprise":
                return self.rendre(200, r.reprendre(o["par"]))
            return self.rendre(404, {"erreur": "adresse inconnue"})
        except Refus as e:
            return self.rendre(409, {"erreur": str(e)})
        except (ValueError, KeyError, TypeError):
            return self.rendre(400, {"erreur": "demande illisible"})

    def log_message(self, *_):
        pass


def creer(remediation, jetons, port=0, adresse="127.0.0.1"):
    s = ThreadingHTTPServer((adresse, port), Portier)
    s.r, s.jetons = remediation, jetons
    return s


def main():
    jetons = {"agent": os.environ.get("JETON_AGENT", ""), "astreinte": os.environ.get("JETON_ASTREINTE", "")}
    if not all(jetons.values()) or jetons["agent"] == jetons["astreinte"]:
        sys.exit("JETON_AGENT et JETON_ASTREINTE sont obligatoires, et différents : l'agent ne s'approuve pas lui-même")
    lire = lambda n: json.loads(pathlib.Path(os.environ.get(n.upper(), ICI / f"{n}.json")).read_text(encoding="utf-8"))
    a_blanc = os.environ.get("A_BLANC", "oui") != "non"
    journal = os.environ.get("JOURNAL", "remediation.journal") + (".blanc" if a_blanc else "")      # Un succès à blanc ne prouve rien : il ne compte pas pour monter.
    r = Remediation(lire("politique"), lire("commandes"), pathlib.Path(journal), a_blanc)
    creer(r, jetons, int(os.environ.get("PORT", "8165")), os.environ.get("ADRESSE", "127.0.0.1")).serve_forever()


if __name__ == "__main__":
    main()
