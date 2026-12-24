"""La fidélité, à découvert : découper la réponse en affirmations, chercher chacune dans les extraits, faire la division.

    LLM_BASE_URL=http://127.0.0.1:11700/v1 python3 examples/21/workflows/ragas/fidelite.py
"""
import json
import os
import pathlib
import urllib.request

EXEMPLES = pathlib.Path(__file__).with_name("exemples.jsonl")
LISTE = {"type": "object", "properties": {"affirmations": {"type": "array", "items": {"type": "string"}}}, "required": ["affirmations"]}
AVIS = {"type": "object", "properties": {"raison": {"type": "string"}, "soutenue": {"type": "boolean"}}, "required": ["raison", "soutenue"]}


def demander(consigne, texte, schema):
    corps = {"model": os.environ.get("LLM_MODEL") or "juge", "temperature": 0, "max_tokens": 400,
             "messages": [{"role": "system", "content": consigne}, {"role": "user", "content": texte}],
             "response_format": {"type": "json_schema", "json_schema": {"name": "sortie", "schema": schema}}}
    requete = urllib.request.Request(os.environ["LLM_BASE_URL"] + "/chat/completions", json.dumps(corps).encode(), {"Content-Type": "application/json"})
    with urllib.request.urlopen(requete, timeout=300) as r:
        return json.loads(json.load(r)["choices"][0]["message"]["content"])


def fidelite(extraits, reponse):
    affirmations = demander("Découpe ce texte en affirmations simples, une idée chacune, sans rien ajouter.", reponse, LISTE)["affirmations"]
    avis = [demander("Cette affirmation est-elle soutenue par les extraits, et par eux seuls ? Donne ta raison en une phrase, puis ton avis.",
                     "Extraits :\n" + "\n".join(extraits) + f"\n\nAffirmation : {a}", AVIS) for a in affirmations]
    return sum(a["soutenue"] for a in avis) / len(avis) if avis else None, list(zip(affirmations, avis))


def precision_du_contexte(utiles):
    """utiles : pour chaque extrait, dans l'ordre, sert-il à répondre ? Moyenne des précisions aux rangs utiles."""
    scores = [sum(utiles[:rang]) / rang for rang, utile in enumerate(utiles, 1) if utile]
    return sum(scores) / len(scores) if scores else 0.0


if __name__ == "__main__":
    for x in map(json.loads, EXEMPLES.read_text("utf-8").splitlines()):
        score, details = fidelite(x["extraits"], x["reponse"])
        print(f"\n{x['nom']} : fidélité {score}, précision du contexte {precision_du_contexte(['mot de passe' in e for e in x['extraits']]):.2f}")
        for affirmation, avis in details:
            print(f"  [{'oui' if avis['soutenue'] else 'NON'}] {affirmation}\n        {avis['raison']}")
