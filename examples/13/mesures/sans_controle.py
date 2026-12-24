"""Le même agent, qui croit le modèle sur parole : aucun contrôle de fin. À mesurer avec AGENT=mesures/sans_controle.py.

CONSIGNE=naive : la consigne courte que l'on écrit le premier jour, sans « relis l'état » ni « tu peux échouer ».
CONTROLE=1     : garde le contrôle de fin, pour comparer avec la même consigne.
"""
import json
import os
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "solution/python3"))
import agent  # noqa: E402

if os.environ.get("CONTROLE") != "1":
    agent.Mission.verifier = lambda self, fin: ""
if os.environ.get("CONSIGNE") == "naive":
    agent.REGLES["consigne"] = "Tu es l'agent d'exploitation d'un petit site. Répare ce qui est demandé, puis appelle « terminer »."
    issue = agent.REGLES["terminer"]["function"]["parameters"]["properties"]["issue"]
    issue["description"] = "resolu, impossible ou information"

if __name__ == "__main__":
    for ligne in sys.stdin:
        print(json.dumps(agent.traiter(json.loads(ligne)), ensure_ascii=False), flush=True)
