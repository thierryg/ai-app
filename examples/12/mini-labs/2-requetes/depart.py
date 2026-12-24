"""Mini-lab 2 : transformer une question en recherches, puis réunir les listes de résultats."""
import json

CONSIGNE = """à compléter : dites au modèle de rendre la question autonome et de faire une recherche par information."""


def preparer(question, historique, modele):
    """Demande les recherches au modèle, puis nettoie sa réponse.

    modele(consigne, texte) renvoie un JSON : {"recherches": ["…"]}. Il se trompe parfois : JSON coupé, liste vide,
    doublons, dix recherches. Règles : trois recherches au plus, sans doublon ni vide. En cas de panne, la question d'origine.
    """
    raise NotImplementedError("à compléter")


def tour_de_role(listes, limite):
    """Le premier de chaque liste, puis le deuxième de chaque liste… sans doublon, « limite » résultats au plus."""
    raise NotImplementedError("à compléter")
