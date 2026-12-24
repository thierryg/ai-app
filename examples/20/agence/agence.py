"""L'agence de voyage simulée, et le modèle factice qui la connaît. Un seul fichier, aucune dépendance.

    python3 agence.py [port]

POST /remise   {"pannes": {"hotels": 2}, "refus": {"paiements": 402}, "muets": {"paiements": 1}, "lenteurs": {"hotels": 3}}
GET  /etat     ce qui est réservé, et tous les appels reçus dans l'ordre
"""
import json
import re
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

CATALOGUE = {  # ville : (train, prix), (hôtel, prix d'une nuit)
    "Lyon": (("T-LYO", 98), ("H-LYO", 89)),
    "Lille": (("T-LIL", 64), ("H-LIL", 95)),
    "Rome": (("T-ROM", 240), ("H-ROM", 210)),
}
ACTIONS = ("trains", "hotels", "paiements", "messages")


class Agence:
    def __init__(self):
        self.verrou = threading.Lock()
        self.remettre({})

    def remettre(self, consignes):
        self.pannes, self.refus = dict(consignes.get("pannes", {})), dict(consignes.get("refus", {}))
        self.muets, self.lenteurs = dict(consignes.get("muets", {})), dict(consignes.get("lenteurs", {}))
        self.appels, self.registre = [], {a: {} for a in ACTIONS}   # registre : clé → ce qui a été fait
        self.sans_cle = 0

    def etat(self):
        return {"appels": self.appels, "sans_cle": self.sans_cle,
                **{a: [d for d in self.registre[a].values() if d["actif"]] for a in ACTIONS}}

    def agir(self, action, cle, corps):
        """Même clé, même résultat : une seule réservation, quel que soit le nombre d'envois."""
        if not cle:
            self.sans_cle += 1
            cle = f"sans-cle-{self.sans_cle}"
        deja = self.registre[action].get(cle)
        if deja and not deja["actif"]:
            return 409, {"erreur": "déjà annulé"}     # Une annulation gagne sur un envoi en retard.
        self.registre[action].setdefault(cle, {"cle": cle, **corps, "actif": True})
        return 201, {"ref": f"{action[0].upper()}-{list(self.registre[action]).index(cle) + 1}"}

    def annuler(self, action, cle):
        """Annuler ce qui n'existe pas encore est permis, et retenu."""
        self.registre[action].setdefault(cle, {"cle": cle})["actif"] = False
        return 200, {"annule": cle}


def modele(messages):
    """Un modèle factice : il cherche un train, puis un hôtel, puis il propose."""
    demande = next(m["content"] for m in messages if m["role"] == "user")
    ville = next((v for v in CATALOGUE if v in demande), None)
    nuits = re.search(r"(\d+) nuit", demande)
    if not ville or not nuits:
        return {"role": "assistant", "content": "Je ne comprends pas la destination ou la durée."}
    outils = [m for m in messages if m["role"] == "tool"]
    if len(outils) < 2:
        nom = ("chercher_trains", "chercher_hotels")[len(outils)]
        return {"role": "assistant", "content": None, "tool_calls": [
            {"id": f"appel-{len(outils) + 1}", "type": "function",
             "function": {"name": nom, "arguments": json.dumps({"ville": ville}, ensure_ascii=False)}}]}
    train, hotel = (json.loads(m["content"])[0]["ref"] for m in outils[:2])
    return {"role": "assistant", "content": json.dumps({"train": train, "hotel": hotel, "nuits": int(nuits[1])})}


class Poignee(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def rendre(self, code, corps):
        donnees = json.dumps(corps, ensure_ascii=False).encode()
        try:
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(donnees)))
            self.end_headers()
            self.wfile.write(donnees)
        except (BrokenPipeError, ConnectionResetError):
            self.close_connection = True               # L'appelant est mort pendant l'attente. L'action, elle, a eu lieu.

    def traiter(self, methode):
        a = self.server.agence
        corps = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}")
        chemin = self.path.strip("/").split("/")
        if chemin == ["remise"]:
            a.remettre(corps)
            return self.rendre(200, {})
        if chemin == ["etat"]:
            return self.rendre(200, a.etat())
        nom = "modele" if chemin[0] == "v1" else chemin[0]
        with a.verrou:
            a.appels.append(f"annuler {nom}" if methode == "DELETE" else nom)
            lenteur = a.lenteurs.get(nom, 0) if methode == "POST" else 0
            if a.pannes.get(nom, 0) > 0 and methode == "POST":
                a.pannes[nom] -= 1
                return self.rendre(503, {"erreur": f"{nom} : service occupé"})
            if nom in a.refus and methode == "POST":
                return self.rendre(a.refus[nom], {"erreur": f"{nom} : refusé"})
        time.sleep(lenteur)
        if nom == "modele":
            return self.rendre(200, {"choices": [{"message": modele(corps["messages"])}], "usage": {"total_tokens": 100}})
        if nom == "catalogue" and len(chemin) == 3:
            from urllib.parse import unquote
            ville = CATALOGUE.get(unquote(chemin[2]))
            rang = {"trains": 0, "hotels": 1}[chemin[1]]
            return self.rendre(200, [dict(zip(("ref", "prix"), ville[rang]))] if ville else [])
        if nom not in ACTIONS:
            return self.rendre(404, {"erreur": "inconnu"})
        with a.verrou:
            code, reponse = a.annuler(nom, chemin[1]) if methode == "DELETE" else a.agir(nom, self.headers.get("Idempotency-Key"), corps)
            muet = methode == "POST" and a.muets.get(nom, 0) > 0
            if muet:
                a.muets[nom] -= 1
        if muet:                                       # Le travail est fait, mais la réponse se perd en route.
            self.close_connection = True
            return self.connection.close()
        self.rendre(code, reponse)

    def do_GET(self):
        self.traiter("GET")

    def do_POST(self):
        self.traiter("POST")

    def do_DELETE(self):
        self.traiter("DELETE")


def servir(port=0, hote="127.0.0.1"):
    serveur = ThreadingHTTPServer((hote, port), Poignee)
    serveur.agence = Agence()
    return serveur


if __name__ == "__main__":
    s = servir(int(sys.argv[1]) if len(sys.argv) > 1 else 8131, "0.0.0.0")
    print(f"agence ouverte sur le port {s.server_port}", flush=True)
    s.serve_forever()
