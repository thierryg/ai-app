"""Fait travailler l'agent instrumenté : un monde simulé, des missions à la suite, et un modèle au choix.

    python3 trafic.py --missions 20                                         modèle simulé, sans carte graphique
    LLM_BASE_URL=http://127.0.0.1:11700/v1 python3 trafic.py --missions 6 --reel
    python3 trafic.py --missions 20 --changement 10                         à la 11e mission, « quelqu'un » change quelque chose
    AGENT="examples/22/solution/rust/target/debug/agent" python3 trafic.py  un autre langage

Les bilans sortent sur la sortie standard, une ligne par mission. OTEL_EXPORTER_OTLP_ENDPOINT vaut http://127.0.0.1:8139 par défaut.
"""
import argparse
import datetime
import http.server
import json
import os
import pathlib
import shlex
import subprocess
import sys
import threading
import time
import urllib.request

ICI = pathlib.Path(__file__).resolve().parent
RACINE = ICI.parents[1]
sys.path.insert(0, str(RACINE.parent / "13/monde"))
import monde  # noqa: E402

DEMANDES = {"simple": "Le cache est en panne. Remets-le en marche.", "disque": "La base ne répond plus. Trouve la cause et répare.",
            "saine": "On me signale une boutique en panne. Vérifie."}
CIBLES = {"simple": "cache", "disque": "base", "saine": "boutique"}


class Relais(http.server.BaseHTTPRequestHandler):
    """Entre l'agent et le modèle, comme une gateway. Après le changement, il ajoute une ligne à la consigne."""

    def do_POST(self):
        corps = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        if self.server.change:
            corps["messages"][0]["content"] = f"Nous sommes le {datetime.datetime.now():%d/%m/%Y, %H:%M:%S.%f}.\n" + corps["messages"][0]["content"]
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.end_headers()
        if self.server.amont:
            entetes = {k: v for k, v in self.headers.items() if k.lower() in ("content-type", "authorization", "traceparent")}
            with urllib.request.urlopen(urllib.request.Request(self.server.amont + "/chat/completions", json.dumps(corps).encode(), entetes), timeout=300) as r:
                for ligne in r:
                    self.wfile.write(ligne)
                    self.wfile.flush()
        else:
            simuler(self, corps)

    def log_message(self, *_):
        pass


def decider(messages):
    """Un modèle simulé qui connaît son métier : constater, réparer, vérifier, conclure."""
    cible = next(c for m, c in CIBLES.items() if DEMANDES[m] == messages[1]["content"])
    faits = [m["tool_calls"][0]["function"]["name"] for m in messages if m.get("tool_calls")]
    if cible == "boutique":
        suite = ["lire_etat"]
    else:
        suite = ["lire_etat", "lire_journal", *(["purger_disque"] if cible == "base" else []), "redemarrer", "lire_etat"]
    if len(faits) < len(suite):
        return suite[len(faits)], {"service": cible}
    return "terminer", {"issue": "information" if cible == "boutique" else "resolu", "compte_rendu": f"Le service {cible} est en marche."}


def simuler(sortie, corps):
    """Le temps d'un vrai moteur : relire ce qui n'est pas en cache, puis écrire. Un jeton fait environ quatre caractères."""
    texte = json.dumps([corps["tools"], corps["messages"]], ensure_ascii=False)
    commun = max((len(os.path.commonprefix([texte, vu])) for vu in sortie.server.vus), default=0) // 4
    sortie.server.vus = [*sortie.server.vus[-7:], texte]
    nom, arguments = decider(corps["messages"])
    entree, ecrits = len(texte) // 4, 12 + len(json.dumps(arguments)) // 3
    time.sleep(0.05 + (entree - commun) / 2500)
    base = {"id": f"sim-{time.time_ns()}", "object": "chat.completion.chunk", "created": 0, "model": corps["model"]}
    appel = {"index": 0, "id": f"a{len(corps['messages'])}", "type": "function", "function": {"name": nom, "arguments": json.dumps(arguments, ensure_ascii=False)}}
    morceaux = [{"choices": [{"index": 0, "delta": {"role": "assistant", "content": ""}, "finish_reason": None}]},
                {"choices": [{"index": 0, "delta": {"tool_calls": [appel]}, "finish_reason": None}]},
                {"choices": [{"index": 0, "delta": {}, "finish_reason": "tool_calls"}]},
                {"choices": [], "usage": {"prompt_tokens": entree, "completion_tokens": ecrits, "total_tokens": entree + ecrits,
                                          "prompt_tokens_details": {"cached_tokens": commun}}}]
    for n, morceau in enumerate(morceaux):
        sortie.wfile.write(f"data: {json.dumps(base | morceau, ensure_ascii=False)}\n\n".encode())
        sortie.wfile.flush()
        if n == 0:
            time.sleep(ecrits / 120)
    sortie.wfile.write(b"data: [DONE]\n\n")


def servir(serveur):
    threading.Thread(target=serveur.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{serveur.server_address[1]}"


def principal():
    o = argparse.ArgumentParser()
    o.add_argument("--missions", type=int, default=10)
    o.add_argument("--changement", type=int, help="nombre de missions avant le changement")
    o.add_argument("--reel", action="store_true")
    o.add_argument("--reglages", default=str(RACINE / "donnees/agent-manuel.json"))
    o.add_argument("--panne", type=int, default=0, help="une mission sur N trouve l'outil arrêté")
    choix = o.parse_args()
    relais = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Relais)
    relais.amont, relais.change, relais.vus = os.environ["LLM_BASE_URL"] if choix.reel else "", False, []
    salle = monde.servir()
    env = os.environ | {"LLM_BASE_URL": servir(relais) + "/v1", "OUTILS_URL": servir(salle), "LLM_MODEL": os.environ.get("LLM_MODEL") or "4b-q4_k_m",
                        "OTEL_EXPORTER_OTLP_ENDPOINT": os.environ.get("OTEL_EXPORTER_OTLP_ENDPOINT", "http://127.0.0.1:8139"),
                        "PRIX": os.environ.get("PRIX", "0.8,0.08,4"), "LLM_PROVIDER": os.environ.get("LLM_PROVIDER", "llama.cpp")}
    commande = shlex.split(os.environ.get("AGENT", f"{sys.executable} {RACINE / 'solution/python3/agent.py'}"))
    with subprocess.Popen([*commande, choix.reglages], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, env=env) as agent:
        for n in range(choix.missions):
            nom = list(DEMANDES)[n % len(DEMANDES)]
            relais.change = choix.changement is not None and n >= choix.changement
            salle.monde = monde.Monde(nom)
            if choix.panne and n % choix.panne == choix.panne - 1:
                salle.monde.executer = lambda *_: {"erreur": "service de supervision injoignable"}
            agent.stdin.write(json.dumps({"tache": DEMANDES[nom], "conversation": f"{nom}-{n + 1}"}) + "\n")
            agent.stdin.flush()
            print(agent.stdout.readline().strip(), flush=True)


if __name__ == "__main__":
    principal()
