"""Pose une question à une API « Chat Completions » et affiche la réponse."""
import json
import os
import sys
import urllib.request


def demander(base, question):
    corps = {"model": "faux-llm-1", "messages": [{"role": "user", "content": question}]}
    requete = urllib.request.Request(
        base + "/chat/completions",
        data=json.dumps(corps).encode(),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(requete, timeout=10) as reponse:
        return json.load(reponse)["choices"][0]["message"]["content"]


if __name__ == "__main__":
    print(demander(os.environ["LLM_BASE_URL"], sys.argv[1]))
