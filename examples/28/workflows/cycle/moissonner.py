"""Transforme les mauvais avis en propositions de cas. Une personne complète, puis ajoute au jeu.

    python3 moissonner.py avis.jsonl > a-completer.jsonl       avis.jsonl : {"retour": "t12", "avis": "mauvais"}
"""
import json
import re
import sys

from commun import ESPACE

PERSONNEL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+|(?:\+33 ?|0)[1-9](?:[ .-]?\d{2}){4}")
cle = lambda q: " ".join(sorted(set(re.findall(r"\w{4,}", q.lower()))))


def main():
    traces = {e["trace"]: e for e in map(json.loads, (ESPACE / "journal.jsonl").read_text(encoding="utf-8").splitlines())}
    stable = json.loads((ESPACE / "etat.json").read_text(encoding="utf-8"))["stable"]
    jeu = json.loads((ESPACE / "versions" / f"{stable}.json").read_text(encoding="utf-8"))["pieces"]["jeu"]
    connues = {cle(json.loads(l)["question"]) for l in jeu.splitlines()}
    groupes = {}
    for l in open(sys.argv[1], encoding="utf-8"):
        a = json.loads(l)
        e = traces.get(a["retour"])
        if a["avis"] == "mauvais" and e and cle(e["question"]) not in connues:
            groupes.setdefault(cle(e["question"]), []).append(e)
    for g in sorted(groupes.values(), key=len, reverse=True):      # La plainte la plus fréquente d'abord.
        e = g[0]
        print(json.dumps({"question": PERSONNEL.sub("[retiré]", e["question"]), "attendu": "À COMPLÉTER", "plaintes": len(g), "version": e["version"], "passages": e["passages"],
                          "reponse_contestee": e["brut"] or e["garde"]}, ensure_ascii=False))
    print(f"{len(groupes)} questions à compléter", file=sys.stderr)


if __name__ == "__main__":
    main()
