"""Un modèle de langage rédige l'explication. Il choisit parmi des causes connues, et cite des preuves numérotées. On vérifie tout.

    LLM_BASE_URL=http://127.0.0.1:11700/v1 LLM_MODEL=… python3 expliquer.py connexions
    … python3 expliquer.py --campagne 3                            # avec, puis sans le classement du veilleur
"""
import argparse
import json
import os
import urllib.request

import parc
from evaluer import apprendre, debut_au_hasard, jouer

CONSIGNE = """Tu aides une personne d'astreinte. Une panne touche plusieurs services, une seule en est la cause.
Un service qui dépend d'un service en panne souffre aussi : la cause est souvent celle dont tous les autres dépendent.
Un changement juste avant la panne est un indice, pas une preuve. Un changement après la panne n'en est pas la cause.
Choisis la cause la plus probable. Cite les numéros des preuves qui la soutiennent. N'invente aucun fait.
Réponds en JSON : {"cause": …, "preuves": [numéros], "phrase": une phrase de vingt-cinq mots au plus}."""


def faits(v, i):
    """Ce que tout le monde peut constater, sans aucun classement."""
    r = [f"{s} : {', '.join(sorted(noms))} anormal à +{(min(noms.values()) - i['debut']) // 60} min" for s, noms in sorted(i["services"].items())]
    r += [f"changement sur {c['service']} à {(c['t'] - i['debut']) // 60:+} min : {c['changement']}" for c in v.changements if i["debut"] - 3600 <= c["t"] <= i["fin"]]
    return r + [f"{s} dépend de {', '.join(b)}" for s, b in v.services.items() if b and (s in i["services"] or set(b) & set(i["services"]))]


def hypotheses(v, i):
    return [f"{c['service']}, {c['points']} points : {p}" for c in v.causes(i)[:3] for p in c["pour"] + [f"CONTRE : {x}" for x in c["contre"]]]


def demander(preuves, services):
    schema = {"type": "object", "additionalProperties": False, "required": ["cause", "preuves", "phrase"], "properties": {
        "cause": {"type": "string", "enum": services}, "preuves": {"type": "array", "items": {"type": "integer", "minimum": 1, "maximum": len(preuves)}, "minItems": 1, "maxItems": 5}, "phrase": {"type": "string"}}}
    corps = {"model": os.environ["LLM_MODEL"], "temperature": 0, "max_tokens": 250, "response_format": {"type": "json_schema", "json_schema": {"name": "cause", "strict": True, "schema": schema}},
             "messages": [{"role": "system", "content": CONSIGNE}, {"role": "user", "content": "\n".join(f"{n}. {p}" for n, p in enumerate(preuves, 1))}]}
    with urllib.request.urlopen(urllib.request.Request(os.environ["LLM_BASE_URL"] + "/chat/completions", json.dumps(corps).encode(), {"Content-Type": "application/json"}), timeout=180) as r:
        return json.loads(json.load(r)["choices"][0]["message"]["content"])


def verifier(r, preuves, services):
    """Ce qu'un programme peut contrôler sans comprendre la phrase. Rend la liste des reproches."""
    reproches = []
    if r["cause"] not in services:
        reproches.append("cause inconnue")
    citees = [preuves[n - 1] for n in r["preuves"] if 1 <= n <= len(preuves)]
    if len(citees) < len(r["preuves"]) or not citees:
        reproches.append("preuve inexistante")
    if not any(r["cause"] in p for p in citees):
        reproches.append("aucune preuve citée ne parle de la cause")
    if any(s != r["cause"] and s in r["phrase"] and not any(s in p for p in citees) for s in services):
        reproches.append("la phrase nomme un service absent des preuves citées")
    if len(r["phrase"].split()) > 40:
        reproches.append("phrase trop longue")
    return reproches


def main():
    p = argparse.ArgumentParser()
    p.add_argument("panne", nargs="?", choices=parc.PANNES)
    p.add_argument("--campagne", type=int, default=0)
    a = p.parse_args()
    instruit, _ = apprendre()
    services = sorted(instruit.services)
    modes = {"faits seuls": faits, "faits et classement": lambda v, i: faits(v, i) + hypotheses(v, i)}
    if not a.campagne:
        v = jouer(instruit, parc.scenario(a.panne))
        preuves = modes["faits et classement"](v, v.incidents[0])
        print("\n".join(f"{n:2}. {t}" for n, t in enumerate(preuves, 1)))
        r = demander(preuves, services)
        print("\n" + json.dumps(r, ensure_ascii=False, indent=1), "\nreproches :", verifier(r, preuves, services) or "aucun")
        return
    bilan = {m: [] for m in modes}
    for panne, (coupable, _, _) in parc.PANNES.items():
        for essai in range(a.campagne):
            debut = debut_au_hasard(panne, essai)
            v = jouer(instruit, parc.scenario(panne, debut, graine=100 + essai))
            i = next(i for i in v.incidents if i["debut"] >= debut)
            ligne = [f"{panne}-{essai}", f"veilleur : {v.causes(i)[0]['service']}"]
            for m, f in modes.items():
                preuves = f(v, i)
                r = demander(preuves, services)
                reproches = verifier(r, preuves, services)
                bilan[m].append((r["cause"] == coupable, not reproches))
                ligne.append(f"{m} : {r['cause']}{' !' if reproches else ''}")
            print(" | ".join(ligne), flush=True)
    for m, x in bilan.items():
        print(f"{m:20} bonne cause {sum(b for b, _ in x)}/{len(x)}, réponse sans reproche {sum(s for _, s in x)}/{len(x)}")


if __name__ == "__main__":
    main()
