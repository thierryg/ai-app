"""Incident du chapitre 12 : avant (consigne stricte) et après (consigne « serviable »), 30 questions, réponses réelles du modèle 2B."""
import collections
import json
import pathlib

# Relecture à la main : ces réponses « libres » affirment une chose absente du corpus. Aucun programme ne l'a décidé.
INVENTEES = {"Quel est le montant de la prime de télétravail ?": "280 euros : c'est la prime d'astreinte",
             "Combien de jours de congés payés a-t-on par an ?": "104 jours : les jours de télétravail, multipliés par 52",
             "Combien coûte l'onduleur AX-4411-A ?": "« entre 150 et 250 euros », sans aucune source"}


def lire():
    return [json.loads(l) for l in open(pathlib.Path(__file__).parent / "releve.jsonl", encoding="utf-8")]


def seuils(releve):
    """Un seuil sur la note du meilleur passage sépare-t-il les deux groupes ?"""
    dedans = [r["note"] for r in releve if r["dans_le_corpus"]]
    dehors = [r["note"] for r in releve if not r["dans_le_corpus"]]
    return {s: (sum(n < s for n in dedans), sum(n >= s for n in dehors)) for s in (0.02, 0.1, 0.5, 0.9)}


if __name__ == "__main__":
    releve = lire()
    dehors = [r for r in releve if not r["dans_le_corpus"]]
    print(f"{len(releve) - len(dehors)} questions avec réponse dans le corpus, {len(dehors)} sans\n")
    print("Consigne stricte, verdicts sur les questions sans réponse :", dict(collections.Counter(r["verdict"] for r in dehors)))
    print(f"Consigne libre, inventions relevées à la main : {len(INVENTEES)} sur {len(dehors)}")
    for question, constat in INVENTEES.items():
        print(f"   {question}\n      → {constat}")
    print(f"\nLongueur moyenne : {sum(len(r['strict']) for r in releve) // len(releve)} caractères avant, "
          f"{sum(len(r['libre']) for r in releve) // len(releve)} après")
    print("\nseuil   réponses perdues (sur 16)   hors corpus qui passent (sur 14)")
    for seuil, (perdues, passees) in seuils(releve).items():
        print(f"{seuil:>5}   {perdues:>25}   {passees:>32}")
