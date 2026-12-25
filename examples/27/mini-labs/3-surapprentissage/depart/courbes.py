"""Mini-lab 3 : lire deux courbes, et dire quoi faire.

« entrainement » et « validation » : listes de pertes, mesurées aux mêmes moments. Plus c'est bas, mieux c'est.
"""


def meilleur_moment(validation, patience=2, gain=0.01):
    """L'indice du modèle à garder.

    On arrête après « patience » mesures de suite sans gain d'au moins « gain » sur la meilleure perte retenue.
    """
    return len(validation) - 1


def diagnostic(entrainement, validation, gain=0.01):
    """Un mot parmi :

    « instable »           une perte n'est pas un nombre fini, ou la dernière dépasse la première
    « sous-apprentissage » l'entraînement baissait encore d'au moins « gain » à la dernière mesure, et la validation aussi
    « surapprentissage »   la validation finit au moins « gain » au-dessus de son minimum, alors que l'entraînement baisse
    « bon »                le reste
    """
    return "bon" if entrainement[-1] < entrainement[0] else "instable"


def suspecte(entrainement, validation, ratio=1.5):
    """Vrai si la validation est trop belle : à la fin, moins de « ratio » fois la perte d'entraînement, et presque nulle (< 0,02)."""
    return False
