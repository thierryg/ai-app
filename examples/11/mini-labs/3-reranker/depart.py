"""Mini-lab 3 : ajouter un reranker et mesurer son apport. Les notes de BGE-reranker sont déjà calculées dans jugements.json."""
import json
import pathlib

QUESTIONS = json.loads((pathlib.Path(__file__).parent / "jugements.json").read_text("utf-8"))


def reclasser(candidats, nombre):
    """Réordonne les « nombre » premiers candidats selon leur note. Les suivants gardent leur place."""
    raise NotImplementedError("à compléter")


def mesurer(nombre):
    """Rend (questions dont la bonne réponse est en tête, questions où elle est dans les cinq premiers, MRR à 10)."""
    raise NotImplementedError("à compléter")
