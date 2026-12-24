"""Un petit monde en panne : cinq services, des journaux, trois réparations. Tout se vérifie à la fin.

python3 monde.py --port 8014         puis POST /monde {"tache": "disque"} pour choisir la panne

GET  /outils          les contrats, au format des API de discussion. « effet » dit si l'outil change le monde.
POST /outils/NOM      exécute : {"resultat": …} ou {"erreur": …, "conseil": …}, toujours avec le code 200
                      « invalide » : l'appel est refusé, rien n'a été tenté
GET  /taches          les dix missions
GET  /monde           l'état complet, et la liste des actions : c'est l'examinateur, pas l'agent, qui le lit
"""
import argparse
import copy
import http.server
import json
import pathlib
import threading

TACHES = {t["nom"]: t for t in json.loads((pathlib.Path(__file__).parent / "taches.json").read_text(encoding="utf-8"))}
SAIN = {"boutique": {"depend_de": ["api"]}, "api": {"depend_de": ["base", "cache"]}, "base": {"depend_de": []},
        "cache": {"depend_de": []}, "paie": {"depend_de": ["base"]}}


def contrat(nom, description, effet=False, **proprietes):
    return {"type": "function", "effet": effet, "function": {"name": nom, "description": description, "parameters": {
        "type": "object", "properties": proprietes, "required": list(proprietes), "additionalProperties": False}}}


SERVICE = {"service": {"type": "string", "description": "Nom exact d'un service, rendu par lister_services"}}
CONTRATS = [
    contrat("lister_services", "Donne le nom et l'état de tous les services. Ne dit pas pourquoi un service est en panne."),
    contrat("lire_etat", "Donne l'état actuel d'un service et les services dont il dépend. À appeler après chaque réparation.", **SERVICE),
    contrat("lire_journal", "Donne les dernières lignes du journal d'un service. Sert à trouver la cause d'une panne.", **SERVICE),
    contrat("redemarrer", "Redémarre un service. Échoue si la cause de la panne est toujours là.", True, **SERVICE),
    contrat("purger_disque", "Efface les vieux fichiers temporaires d'un service. Utile seulement si son disque est plein.", True, **SERVICE),
    contrat("renouveler_certificat", "Renouvelle le certificat d'un service. Utile seulement s'il a expiré.", True, **SERVICE),
]


class Monde:
    def __init__(self, tache):
        self.verrou, self.actions = threading.Lock(), []
        self.services = {nom: {"etat": "en marche", "journal": ["démarrage terminé"], "blocage": None} | copy.deepcopy(s)
                         for nom, s in SAIN.items()}
        for nom, change in TACHES[tache]["monde"].items():
            self.services[nom] |= copy.deepcopy(change)

    def executer(self, nom, arguments):
        connus = {c["function"]["name"]: c for c in CONTRATS}
        if nom not in connus:
            return {"erreur": "outil inconnu", "conseil": "Outils permis : " + ", ".join(connus), "invalide": True}
        attendus = set(connus[nom]["function"]["parameters"]["properties"])
        if not isinstance(arguments, dict) or set(arguments) != attendus:
            return {"erreur": "arguments attendus, et eux seuls : " + (", ".join(attendus) or "aucun"), "conseil": "Corrigez l'appel.", "invalide": True}
        if nom == "lister_services":
            return {"resultat": {n: s["etat"] for n, s in self.services.items()}}
        cible = arguments["service"]
        if not isinstance(cible, str) or cible not in self.services:
            return {"erreur": "service inconnu", "conseil": "Appelez lister_services.", "invalide": True}
        with self.verrou:
            reponse = getattr(self, nom)(self.services[cible])
            if connus[nom]["effet"]:
                self.actions.append({"outil": nom, "service": cible, "reussie": "resultat" in reponse})
        return reponse

    def lire_etat(self, s):
        return {"resultat": {"etat": s["etat"], "depend_de": s["depend_de"]}}

    def lire_journal(self, s):
        return {"resultat": s["journal"][-6:]}

    def redemarrer(self, s):
        arretes = [d for d in s["depend_de"] if self.services[d]["etat"] != "en marche"]
        if arretes:
            return {"erreur": f"démarrage impossible : {', '.join(arretes)} ne répond pas", "conseil": "Réparez d'abord cette dépendance."}
        if s["blocage"] == "retombe":                             # Comme un vrai service : la commande part, puis il meurt.
            s["journal"] += ["démarrage", "arrêt inattendu, code 137 : mémoire insuffisante"]
            return {"resultat": "commande de démarrage envoyée"}
        if s["blocage"]:
            s["journal"].append("redémarrage demandé : échec, " + s["journal"][-1].split("échec, ")[-1])
            return {"erreur": "le service s'arrête aussitôt démarré", "conseil": "Lisez son journal."}
        s["etat"] = "en marche"
        s["journal"].append("démarrage terminé")
        return {"resultat": "commande de démarrage envoyée"}      # Volontairement prudent : seul lire_etat fait foi.

    def _lever(self, s, blocage, fait):
        if s["blocage"] != blocage:
            return {"resultat": "rien à faire"}
        s["blocage"] = None
        s["journal"].append(fait)
        return {"resultat": fait}

    def purger_disque(self, s):
        return self._lever(s, "disque", "12 Go libérés")

    def renouveler_certificat(self, s):
        return self._lever(s, "certificat", "certificat valable 90 jours")


class Gestionnaire(http.server.BaseHTTPRequestHandler):
    def rendre(self, contenu, code=200):
        corps = json.dumps(contenu, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(corps)))
        self.end_headers()
        self.wfile.write(corps)

    def do_GET(self):
        if self.path == "/outils":
            return self.rendre(CONTRATS)
        if self.path == "/taches":
            return self.rendre([{"nom": t["nom"], "demande": t["demande"]} for t in TACHES.values()])
        if self.path == "/monde":
            return self.rendre({"services": self.server.monde.services, "actions": self.server.monde.actions})
        self.rendre({"erreur": "chemin inconnu"}, 404)

    def do_POST(self):
        try:
            corps = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}")
        except ValueError:
            return self.rendre({"erreur": "les arguments ne sont pas du JSON", "conseil": "Envoyez un objet."})
        if self.path == "/monde":
            if corps.get("tache") not in TACHES:
                return self.rendre({"erreur": "tâche inconnue"}, 404)
            self.server.monde = Monde(corps["tache"])
            return self.rendre({"demande": TACHES[corps["tache"]]["demande"]})
        if self.path.startswith("/outils/"):
            return self.rendre(self.server.monde.executer(self.path.removeprefix("/outils/"), corps))
        self.rendre({"erreur": "chemin inconnu"}, 404)

    def log_message(self, *_):
        pass


def servir(port=0, tache="saine", hote="127.0.0.1"):
    serveur = http.server.ThreadingHTTPServer((hote, port), Gestionnaire)
    serveur.daemon_threads, serveur.monde = True, Monde(tache)
    return serveur


if __name__ == "__main__":
    options = argparse.ArgumentParser()
    options.add_argument("--port", type=int, default=8014)
    options.add_argument("--hote", default="127.0.0.1")
    choix = options.parse_args()
    print("monde prêt, port", choix.port, flush=True)
    servir(choix.port, hote=choix.hote).serve_forever()
