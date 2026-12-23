"""Un appel au modèle avec des outils. Aucun outil n'est exécuté ici."""
import json
import os
import pathlib
import urllib.request

DONNEES = pathlib.Path(__file__).resolve().parent.parent / "donnees"


def appeler(messages, outils, temperature=0):
    corps = {"model": os.environ.get("LLM_MODEL") or "faux-llm-1", "messages": messages, "tools": outils,
             "temperature": temperature, "max_completion_tokens": 300}
    requete = urllib.request.Request(os.environ["LLM_BASE_URL"] + "/chat/completions", json.dumps(corps).encode(),
                                     {"Content-Type": "application/json"})
    with urllib.request.urlopen(requete, timeout=120) as reponse:
        recu = json.load(reponse)
    return recu["choices"][0]["message"], recu["usage"]["prompt_tokens"]


def outil(nom, description, /, **proprietes):
    """Fabrique un contrat court : chaque propriété est un couple (type, description)."""
    return {"type": "function", "function": {"name": nom, "description": description, "parameters": {
        "type": "object", "properties": {p: {"type": t, "description": d} for p, (t, d) in proprietes.items()},
        "required": list(proprietes), "additionalProperties": False}}}
