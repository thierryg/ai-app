"""Mini-lab 3 : chercher de petits morceaux précis, transmettre au modèle la section entière."""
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
    """Une liste de couples (identifiant du parent, phrase). Coupez après « . », « ! », « ? » ou un saut de ligne."""
    raise NotImplementedError("à compléter")


def chercher(question, parents, k=2):
    """Note chaque enfant par le nombre de mots partagés avec la question, puis renvoie les k premiers PARENTS distincts.

    À égalité, l'enfant le plus court gagne, puis l'ordre du corpus.
    """
    raise NotImplementedError("à compléter")
