"""Le même appel en Python : on extrait seulement le texte de la réponse."""
import json
import os
import urllib.request

corps = {"model": "faux-llm-1", "messages": [{"role": "user", "content": "Bonjour"}]}
requete = urllib.request.Request(
    os.environ["LLM_BASE_URL"] + "/chat/completions",
    data=json.dumps(corps).encode(),
    headers={"Content-Type": "application/json"},
)
with urllib.request.urlopen(requete, timeout=30) as reponse:
    objet = json.load(reponse)
print(objet["choices"][0]["message"]["content"])
print("jetons utilisés :", objet["usage"]["total_tokens"])
