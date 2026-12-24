"""Passerelle MCP : un serveur pour les clients, un client pour les serveurs. Elle filtre, échange les jetons et journalise."""
import concurrent.futures
import contextvars
import hashlib
import http.server
import json
import os
import pathlib
import sys
import threading
import time
import urllib.parse
import urllib.request

sys.path[:0] = [os.environ.get("SOLUTION_PYTHON", os.path.join(os.path.dirname(__file__), "../../solution/python3"))]
import serveur  # noqa: E402
from client import Client, ErreurMCP, jeton_de  # noqa: E402

JETON_RECU = contextvars.ContextVar("jeton")                  # Propre à chaque demande : jamais une variable globale (chapitre 15).
VERROU = threading.Lock()


def amonts():
    """{"paris": "http://supervision-paris:8117/mcp", …} : décidé par nous, jamais par un client."""
    return json.loads(os.environ["AMONTS"])


# ---- Jamais le jeton reçu : un nouveau, pour ce serveur-là ----

def echanger(ressource, droits):
    corps = urllib.parse.urlencode({"grant_type": "urn:ietf:params:oauth:grant-type:token-exchange", "client_id": "passerelle", "client_secret": os.environ["SECRET_PASSERELLE"],
                                    "subject_token": JETON_RECU.get(), "resource": ressource, "scope": droits}).encode()
    with urllib.request.urlopen(os.environ["JETONS_URL"] + "/token", corps, timeout=10) as r:
        return json.load(r)["access_token"]


def vers(nom, capacites, droits="lire"):
    url = amonts()[nom]
    jeton = echanger(url, droits)
    return Client(url, lambda: jeton, capacites, delai=20)


# ---- Le catalogue approuvé : une définition qui change est retirée, jusqu'à relecture ----

def empreinte(outil):
    """Toute la définition compte : le modèle lit la description, et aussi celle de chaque argument."""
    return hashlib.sha256(json.dumps(outil, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def approuves():
    chemin = pathlib.Path(os.environ["CATALOGUE"])
    return json.loads(chemin.read_text()) if chemin.exists() else {}


def approuver(outils):
    with VERROU:
        pathlib.Path(os.environ["CATALOGUE"]).write_text(json.dumps(approuves() | {o["name"]: empreinte(o) for o in outils}, indent=1))


def collecter(nom, capacites, droits):
    try:
        return [o | {"name": f"{nom}__{o['name']}"} for o in vers(nom, capacites, droits).outils()]
    except (OSError, ErreurMCP) as e:                         # Un serveur en panne ne doit pas cacher les autres.
        print(json.dumps({"amont": nom, "etat": "injoignable", "cause": str(e)}, ensure_ascii=False), file=sys.stderr, flush=True)
        return []


def catalogue(capacites, droits, tout=False):
    contexte = [contextvars.copy_context() for _ in amonts()]
    with concurrent.futures.ThreadPoolExecutor(8) as groupe:
        listes = [groupe.submit(c.run, collecter, nom, capacites, droits) for c, nom in zip(contexte, sorted(amonts()))]
        outils = [o for f in listes for o in f.result()]
    if tout:
        return outils
    connus = approuves()
    for o in outils:
        if connus.get(o["name"]) != empreinte(o):
            print(json.dumps({"quarantaine": o["name"], "raison": "définition modifiée" if o["name"] in connus else "jamais relue"}, ensure_ascii=False), file=sys.stderr, flush=True)
    return [o for o in outils if connus.get(o["name"]) == empreinte(o)]


# ---- Les mêmes nœuds de protocole que le serveur ; seule la réponse change ----

def repondre(methode, params, client, qui):
    droits = " ".join(d for d in ("lire", "agir") if d in qui["droits"])
    if methode == "server/discover":
        return serveur.cache({"supportedVersions": [serveur.VERSION], "capabilities": {"tools": {}},
                              "instructions": "Supervision de plusieurs sites. Le préfixe de l'outil nomme le site."}, "public")
    if methode == "tools/list":
        return serveur.cache({"tools": catalogue(client, droits)}, "private")
    if methode != "tools/call":
        raise serveur.Erreur(-32601, f"méthode inconnue en version {serveur.VERSION}")
    site, _, outil = str(params.get("name")).partition("__")
    if site not in amonts() or params["name"] not in {o["name"] for o in catalogue(client, droits)}:
        raise serveur.Erreur(-32602, "outil inconnu, ou en attente de relecture")
    suite = {cle: params[cle] for cle in ("inputResponses", "requestState") if cle in params}   # L'état appartient au serveur : transmis tel quel.
    try:
        r = vers(site, client, droits).demander("tools/call", name=outil, arguments=params.get("arguments", {}), **suite)
    except ErreurMCP as e:
        if e.statut == 403:
            raise serveur.DroitManquant(e.data.get("droit", "?")) from None
        raise serveur.Erreur(e.code or -32603, f"{site} : {e}", e.data or None) from None
    except OSError:
        return serveur.texte(f"Le site {site} ne répond pas. Dites que son état est inconnu.", erreur=True)
    for question in r.get("inputRequests", {}).values():      # « Redémarrer atlas ? » : lequel ? La personne doit savoir ce qu'elle signe.
        question["params"]["message"] = f"[{site}] {question['params']['message']}"
    return {k: v for k, v in r.items() if k != "_meta"}


class Http(serveur.Http):
    def do_POST(self):
        JETON_RECU.set((self.headers.get("Authorization") or "").partition(" ")[2].strip())
        super().do_POST()


serveur.repondre = repondre

if __name__ == "__main__":
    if sys.argv[1] == "approuver":                            # Geste d'une personne, après lecture. Pas une étape automatique.
        JETON_RECU.set(jeton_de(sys.argv[2], os.environ["RESSOURCE"]))
        for _ in range(20):
            outils = catalogue({"elicitation": {}}, "lire agir", tout=True)
            if len({o["name"].partition("__")[0] for o in outils}) == len(amonts()):
                break
            time.sleep(0.5)
        for o in outils:
            print(o["name"], "|", o["description"])
        approuver(outils)
    else:
        http.server.ThreadingHTTPServer((os.environ.get("ADRESSE", "127.0.0.1"), int(sys.argv[1])), Http).serve_forever()
