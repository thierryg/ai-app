"""Mini-lab 3, corrigé."""
import json
import pathlib
import re

CORPUS = pathlib.Path(__file__).resolve().parents[2] / "donnees/structure.jsonl"


def sections():
    """Les parents : {identifiant: texte}, titre compris."""
    return {f["id"]: f"{f['titre']}. {f['texte']}" for f in map(json.loads, open(CORPUS, encoding="utf-8")) if f["equipe"] != "achats"}


def mots(texte):
    return set(re.findall(r"\w{3,}", texte.casefold()))


def enfants(parents):
    return [(i, phrase.strip()) for i, texte in parents.items() for phrase in re.split(r"(?<=[.!?])\s+|\n+", texte) if mots(phrase)]


def chercher(question, parents, k=2):
    cherches = mots(question)
    notes = [(-len(cherches & mots(phrase)), len(phrase), rang, i) for rang, (i, phrase) in enumerate(enfants(parents))]
    return list(dict.fromkeys(i for note, _, _, i in sorted(notes) if note))[:k]


if __name__ == "__main__":
    parents = sections()
    print(len(parents), "parents,", len(enfants(parents)), "enfants")
    for question in ("Combien d'appareils chaque personne peut-elle enregistrer ?",
                     "Au bout de combien de temps la personne de secours est-elle appelée ?"):
        meilleur = chercher(question, parents, 1)[0]
        phrase = max((p for i, p in enfants(parents) if i == meilleur), key=lambda p: len(mots(question) & mots(p)))
        print(f"\n{question}\n  enfant ({len(phrase.split())} mots) : {phrase}")
        print(f"  parent ({len(parents[meilleur].split())} mots) : {parents[meilleur].splitlines()[0]}…")
