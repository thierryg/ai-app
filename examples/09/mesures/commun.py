"""Un appel de modèle, partagé par les mesures. LLM_BASE_URL et LLM_MODEL viennent de l'environnement."""
import json
import os
import urllib.request


def appeler(messages, **options):
    base = os.environ.get("LLM_BASE_URL", "http://127.0.0.1:11700/v1")
    corps = {"model": os.environ.get("LLM_MODEL", "q8_0"), "messages": messages, "temperature": 0, **options}
    requete = urllib.request.Request(base + "/chat/completions", json.dumps(corps).encode(), {"Content-Type": "application/json"})
    with urllib.request.urlopen(requete, timeout=120) as reponse:
        recu = json.load(reponse)
    return recu["choices"][0]["message"]["content"], recu["usage"]
