"""Où est l'erreur ? On relit les réponses enregistrées du modèle 4B, et on remonte le tuyau : découpage, recherche, génération."""
import collections
import sys

from commun import DONNEES, lire

sys.path.insert(0, str(DONNEES))
from preparer import normaliser  # noqa: E402

JUGEES = {q["question"]: q for q in lire("questions.jsonl")}


def coupable(trace, fragments):
    question = JUGEES[trace["question"]]
    if trace["juste"]:
        return "juste"
    if question["genre"] == "absente":
        return "hors corpus"
    if trace["recherche"]:                      # Toutes les preuves étaient sous les yeux du modèle.
        return "génération"
    entieres = all(any(normaliser(p) in f for f in fragments) for p in question["preuves"])
    return "recherche" if entieres else "découpage"


if __name__ == "__main__":
    causes = ["juste", "découpage", "recherche", "génération", "hors corpus"]
    print("étape", *(f"{c:>12}" for c in causes))
    for etape in range(6):
        fragments = [normaliser(f["texte"]) for f in lire("structure.jsonl" if etape else "naif.jsonl")]
        comptes = collections.Counter(coupable(t, fragments) for t in lire("releve-4b.jsonl") if t["etape"] == etape)
        print(f"{etape:>5}", *(f"{comptes[c]:>12}" for c in causes))
    print("\nUn exemple par cause, avec le découpage naïf :")
    fragments, vus = [normaliser(f["texte"]) for f in lire("naif.jsonl")], {"juste"}
    for t in lire("releve-4b.jsonl"):
        cause = coupable(t, fragments)
        if t["etape"] == 0 and cause not in vus:
            vus.add(cause)
            print(f"  {cause:<12} {t['question']}\n{'':15}→ {t['reponse'][:140]}")
