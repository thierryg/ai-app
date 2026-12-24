"""Le même petit programme CrewAI, face au même modèle récité : seule la version du framework change.

python sonde.py texte|natif      à lancer avec l'interprète de l'environnement à étudier. Écrit un objet JSON.
« texte » : le modèle écrit ses actions en toutes lettres, comme le demandaient les anciennes consignes.
« natif » : il utilise les appels d'outils du protocole.
"""
import contextlib
import http.server
import importlib.metadata
import json
import logging
import sys
import threading
import warnings

warnings.filterwarnings("ignore")
logging.disable(logging.CRITICAL)
from crewai import LLM, Agent, Crew, Task  # noqa: E402
from crewai.tools import tool  # noqa: E402

GESTES, REQUETES, APPELS, MONDE = ("lire_etat", "reparer", "lire_etat"), [], [], {"cache": "en panne"}


def reponse(mode, n):
    if n >= len(GESTES):
        return {"content": "Thought: c'est fini\nFinal Answer: Le cache est réparé."}, "stop"
    if mode == "texte":
        return {"content": f'Thought: je continue\nAction: {GESTES[n]}\nAction Input: {{"service": "cache"}}'}, "stop"
    return {"content": None, "tool_calls": [{"id": f"a{n}", "type": "function", "function": {"name": GESTES[n], "arguments": '{"service": "cache"}'}}]}, "tool_calls"


class Modele(http.server.BaseHTTPRequestHandler):
    def do_POST(self):
        REQUETES.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
        message, raison = reponse(sys.argv[1], len(REQUETES) - 1)
        corps = json.dumps({"id": "r", "object": "chat.completion", "created": 0, "model": "recite",
                            "choices": [{"index": 0, "message": {"role": "assistant", **message}, "finish_reason": raison}],
                            "usage": {"prompt_tokens": 90, "completion_tokens": 10, "total_tokens": 100}}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(corps)))
        self.end_headers()
        self.wfile.write(corps)

    def log_message(self, *_):
        pass


@tool
def lire_etat(service: str) -> str:
    """Donne l'état d'un service."""
    APPELS.append("lire_etat")
    return MONDE[service]


@tool
def reparer(service: str) -> str:
    """Répare un service."""
    APPELS.append("reparer")
    MONDE[service] = "en marche"
    return "commande envoyée"


serveur = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Modele)
threading.Thread(target=serveur.serve_forever, daemon=True).start()
llm = LLM(model="recite", provider="openai", base_url=f"http://127.0.0.1:{serveur.server_address[1]}/v1", api_key="inutile")
exploitant = Agent(role="Exploitant", goal="Réparer", backstory="Prudent.", llm=llm, tools=[lire_etat, reparer])
tache = Task(description="Répare le cache.", expected_output="Un compte rendu", agent=exploitant)
with contextlib.redirect_stdout(sys.stderr):
    try:
        resultat = Crew(agents=[exploitant], tasks=[tache]).kickoff().raw
    except Exception as erreur:
        resultat = f"{type(erreur).__name__}: {erreur}"
print("RELEVE" + json.dumps({"version": importlib.metadata.version("crewai"), "mode": sys.argv[1], "resultat": resultat, "outils_executes": APPELS,
                             "monde": MONDE["cache"], "requetes": REQUETES}, ensure_ascii=False), flush=True)
