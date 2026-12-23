"""Trente questions à réponse courte, notées par une règle. LLM_BASE_URL désigne le serveur."""
import concurrent.futures
import json
import os
import pathlib
import re
import sys
import urllib.request


def poser(question, modele):
    corps = {"model": modele, "temperature": 0, "max_tokens": 40, "messages": [{"role": "user", "content": question["q"]}]}
    if os.environ.get("LLM_REASONING_EFFORT"):
        corps["reasoning_effort"] = os.environ["LLM_REASONING_EFFORT"]
    requete = urllib.request.Request(os.environ["LLM_BASE_URL"] + "/chat/completions", json.dumps(corps).encode(),
                                     {"Content-Type": "application/json"})
    with urllib.request.urlopen(requete, timeout=120) as reponse:
        texte = json.load(reponse)["choices"][0]["message"]["content"]
    texte = texte.strip().strip("`*.« »\"").replace("\u202f", " ").strip()
    return texte, bool(re.search(question["r"], texte.lower()))


if __name__ == "__main__":
    questions = json.loads((pathlib.Path(__file__).parent / "questions.json").read_text())
    with concurrent.futures.ThreadPoolExecutor(4) as executeur:
        resultats = list(executeur.map(lambda q: poser(q, sys.argv[1]), questions))
    for question, (texte, juste) in zip(questions, resultats):
        if not juste:
            print(f"   faux : {question['q'][:62]!r} → {texte[:40]!r}")
    print(f"{sys.argv[1]} : {sum(j for _, j in resultats)} / {len(questions)}")
