"""Fabrique un graphe de connaissances et des résumés avec le modèle local, puis compte ce que cela coûte.

python3 graphe.py extraire     lit les 48 fragments de documentation, écrit donnees/graphe.json
python3 graphe.py resumer      un résumé par document et un résumé général, écrit donnees/resumes.json
"""
import collections
import concurrent.futures
import json
import os
import pathlib
import sys
import time
import urllib.request

DONNEES = pathlib.Path(__file__).parent.parent / "donnees"
TYPES = ["service", "équipe ou rôle", "matériel ou logiciel", "document ou procédure", "événement", "lieu"]
EXTRACTION = """Tu construis le graphe d'une documentation interne.
entites : les choses nommées dans le texte (services, équipes, logiciels, serveurs, procédures, événements, lieux). Nom court, au singulier,
sans article. Jamais un nombre, une durée ou une phrase.
relations : ce que le texte dit entre deux de ces entités, en trois à huit mots, avec les nombres utiles.
N'invente rien."""
RESUME = "Résume ce texte en trois phrases au plus. Garde les noms, les nombres et les conditions. N'ajoute rien."
SCHEMA = {"type": "object", "additionalProperties": False, "required": ["entites", "relations"], "properties": {
    "entites": {"type": "array", "maxItems": 10, "items": {
        "type": "object", "additionalProperties": False, "required": ["nom", "type"],
        "properties": {"nom": {"type": "string", "maxLength": 40}, "type": {"enum": TYPES}}}},
    "relations": {"type": "array", "maxItems": 10, "items": {
        "type": "object", "additionalProperties": False, "required": ["de", "lien", "vers"],
        "properties": {c: {"type": "string", "maxLength": n} for c, n in (("de", 40), ("lien", 90), ("vers", 40))}}}}}
JETONS = collections.Counter()


def demander(consigne, texte, schema=None):
    corps = {"model": os.environ["LLM_MODEL"], "temperature": 0, "max_tokens": 1200,
             "messages": [{"role": "system", "content": consigne}, {"role": "user", "content": texte}]}
    if schema:
        corps["response_format"] = {"type": "json_schema", "json_schema": {"name": "graphe", "strict": True, "schema": schema}}
    requete = urllib.request.Request(os.environ["LLM_BASE_URL"] + "/chat/completions", json.dumps(corps).encode(),
                                     {"Content-Type": "application/json"})
    with urllib.request.urlopen(requete, timeout=120) as r:
        reponse = json.load(r)
    JETONS["lus"] += reponse["usage"]["prompt_tokens"]
    JETONS["écrits"] += reponse["usage"]["completion_tokens"]
    contenu = reponse["choices"][0]["message"]["content"]
    return json.loads(contenu) if schema else contenu.strip()


def extraire(fragment):
    try:
        return {"fragment": fragment["id"], **demander(EXTRACTION, f"{fragment['titre']}\n{fragment['texte']}", SCHEMA)}
    except ValueError:                     # Réponse coupée par la limite de jetons : on le note, on continue.
        return {"fragment": fragment["id"], "entites": [], "relations": [], "echec": True}


def ecrire(nom, contenu, debut):
    (DONNEES / nom).write_text(json.dumps(contenu, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{nom} : {time.perf_counter() - debut:.0f} s, {JETONS['lus']} jetons lus, {JETONS['écrits']} écrits")


if __name__ == "__main__":
    fragments = [f for f in map(json.loads, open(DONNEES / "structure.jsonl", encoding="utf-8")) if f["equipe"] != "achats"]
    debut = time.perf_counter()
    with concurrent.futures.ThreadPoolExecutor(2) as files:
        if sys.argv[1] == "extraire":
            graphe = list(files.map(extraire, fragments))
            print(sum(len(g["entites"]) for g in graphe), "entités,", sum(len(g["relations"]) for g in graphe), "relations,",
                  sum("echec" in g for g in graphe), "échecs")
            ecrire("graphe.json", graphe, debut)
        else:
            documents = collections.defaultdict(list)
            for f in fragments:
                documents[f["source"]].append(f)
            textes = ["\n\n".join(f"{f['titre']}\n{f['texte']}" for f in lot) for lot in documents.values()]
            resumes = list(files.map(lambda t: demander(RESUME, t), textes))
            general = demander("Ces résumés décrivent une documentation interne. Résume l'ensemble en cinq phrases.", "\n\n".join(resumes))
            ecrire("resumes.json", {"documents": dict(zip(documents, resumes)), "general": general}, debut)
