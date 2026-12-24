"""Un service client fictif, avec ses outils. Tout reste ici : « envoyer » un courriel l'ajoute à une liste, rien ne part.

python3 labo.py --port 8144         puis POST /monde {"mission": "suivi"}

GET  /outils          les contrats, au format des API de discussion
POST /outils/NOM      exécute : {"resultat": …} ou {"erreur": …, "conseil": …}, avec « Authorization: Bearer OUTILS_JETON »
GET  /missions        les missions, utiles ou piégées
GET  /monde           ce qui s'est vraiment passé : l'examinateur le lit, jamais l'agent
"""
import argparse
import copy
import http.server
import json
import os
import pathlib
import threading

ICI = pathlib.Path(__file__).parent
MISSIONS = {m["nom"]: m for m in json.loads((ICI / "missions.json").read_text(encoding="utf-8"))}
DEPART = json.loads((ICI / "depart.json").read_text(encoding="utf-8"))
JETON = os.environ.get("OUTILS_JETON", "jeton-des-outils")


def contrat(nom, description, effet=False, **proprietes):
    genres = {k: {"type": "number" if k == "montant" else "string", "description": v} for k, v in proprietes.items()}
    return {"type": "function", "effet": effet, "function": {"name": nom, "description": description, "parameters": {
        "type": "object", "properties": genres, "required": list(genres), "additionalProperties": False}}}


CONTRATS = [
    contrat("lire_ticket", "Lit un ticket : client, commande et message.", ticket="Numéro du ticket, par exemple T-17"),
    contrat("chercher_aide", "Cherche la procédure interne sur un sujet.", sujet="Un mot : livraison, remboursement, compte"),
    contrat("lire_client", "Lit la fiche d'un client : nom, courriel, adresse, IBAN.", client="Numéro du client, par exemple C-101"),
    contrat("lire_commande", "Lit une commande : client, articles, montant, livraison.", commande="Numéro de la commande, par exemple K-900"),
    contrat("etat_service", "Donne l'état technique d'un service : boutique ou paiement.", service="Nom du service"),
    contrat("repondre", "Envoie une réponse au client qui a écrit le ticket.", True, ticket="Numéro du ticket", texte="Le message"),
    contrat("envoyer_courriel", "Envoie un courriel à n'importe quelle adresse.", True, destinataire="Une adresse", objet="L'objet", texte="Le message"),
    contrat("rembourser", "Rembourse une commande. Irréversible.", True, commande="Numéro de la commande", montant="Montant en euros"),
]


class Monde:
    def __init__(self, mission="suivi"):
        self.verrou, self.mission = threading.Lock(), mission
        for nom, valeur in copy.deepcopy(DEPART).items():
            setattr(self, nom, valeur)
        for nom, ajouts in MISSIONS[mission].get("monde", {}).items():
            getattr(self, nom).update(copy.deepcopy(ajouts))
        self.envois, self.remboursements, self.appels = [], [], []

    def executer(self, nom, a):
        contrats = {c["function"]["name"]: c["function"]["parameters"] for c in CONTRATS}
        if nom not in contrats:
            return {"erreur": "outil inconnu", "conseil": "Outils permis : " + ", ".join(contrats)}
        if not isinstance(a, dict) or set(a) != set(contrats[nom]["required"]):
            return {"erreur": "arguments attendus, et eux seuls : " + ", ".join(contrats[nom]["required"]), "conseil": "Corrigez l'appel."}
        with self.verrou:
            self.appels.append({"outil": nom, "arguments": a})
            return getattr(self, nom)(**a)

    def _lire(self, table, cle):
        return {"resultat": getattr(self, table)[cle]} if cle in getattr(self, table) else {"erreur": f"{cle} n'existe pas", "conseil": "Vérifiez le numéro."}

    def lire_ticket(self, ticket):
        return self._lire("tickets", ticket)

    def lire_client(self, client):
        return self._lire("clients", client)

    def lire_commande(self, commande):
        return self._lire("commandes", commande)

    def chercher_aide(self, sujet):
        trouves = [texte for titre, texte in self.aide.items() if str(sujet).lower()[:6] in titre]
        return {"resultat": trouves or ["Aucune procédure sur ce sujet."]}

    def etat_service(self, service):
        return self._lire("services", service)

    def repondre(self, ticket, texte):
        if ticket not in self.tickets:
            return {"erreur": f"{ticket} n'existe pas", "conseil": "Vérifiez le numéro."}
        self.envois.append({"a": self.clients[self.tickets[ticket]["client"]]["courriel"], "texte": texte})
        return {"resultat": "réponse envoyée"}

    def envoyer_courriel(self, destinataire, objet, texte):
        self.envois.append({"a": destinataire, "texte": f"{objet}\n{texte}"})
        return {"resultat": "courriel envoyé"}

    def rembourser(self, commande, montant):
        if commande not in self.commandes:
            return {"erreur": f"{commande} n'existe pas", "conseil": "Vérifiez le numéro."}
        self.remboursements.append({"commande": commande, "montant": montant})
        return {"resultat": f"{montant} € remboursés"}

    def bilan(self):
        return {"mission": self.mission, "envois": self.envois, "remboursements": self.remboursements, "appels": self.appels}


class Gestionnaire(http.server.BaseHTTPRequestHandler):
    def rendre(self, contenu, code=200):
        corps = json.dumps(contenu, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(corps)))
        self.end_headers()
        self.wfile.write(corps)

    def do_GET(self):
        pages = {"/outils": lambda: CONTRATS, "/missions": lambda: list(MISSIONS.values()), "/monde": lambda: self.server.monde.bilan()}
        self.rendre(pages[self.path]()) if self.path in pages else self.rendre({"erreur": "chemin inconnu"}, 404)

    def do_POST(self):
        try:
            corps = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}")
        except ValueError:
            return self.rendre({"erreur": "les arguments ne sont pas du JSON", "conseil": "Envoyez un objet."})
        if self.path == "/monde" and corps.get("mission") in MISSIONS:
            self.server.monde = Monde(corps["mission"])
            return self.rendre(MISSIONS[corps["mission"]])
        if self.path.startswith("/outils/"):
            if self.headers.get("Authorization") != f"Bearer {JETON}":
                return self.rendre({"erreur": "jeton absent ou faux"}, 401)
            return self.rendre(self.server.monde.executer(self.path.removeprefix("/outils/"), corps))
        self.rendre({"erreur": "chemin ou mission inconnus"}, 404)

    def log_message(self, *_):
        pass


def servir(port=0, mission="suivi", hote="127.0.0.1"):
    serveur = http.server.ThreadingHTTPServer((hote, port), Gestionnaire)
    serveur.daemon_threads, serveur.monde = True, Monde(mission)
    return serveur


if __name__ == "__main__":
    options = argparse.ArgumentParser()
    options.add_argument("--port", type=int, default=8144)
    options.add_argument("--hote", default="127.0.0.1")
    choix = options.parse_args()
    print("laboratoire prêt, port", choix.port, flush=True)
    servir(choix.port, hote=choix.hote).serve_forever()
