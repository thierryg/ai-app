"""Étalonner un juge : il note de 1 à 5, l'humain dit « acceptable » ou non. À partir de quelle note accepter ?"""


def kappa(humains, juges):
    """Accord corrigé du hasard, entre deux listes de booléens. Rend None si le hasard explique tout."""
    return sum(h == j for h, j in zip(humains, juges)) / len(humains)       # À corriger : ce n'est que le taux d'accord.


def choisir_seuil(notes, humains):
    """Le seuil de 2 à 5 qui donne le meilleur kappa. À égalité, le plus sévère. Aucun ne convient : None."""
    raise NotImplementedError


def etalonner(notes, humains, exige=0.6):
    """Choisit le seuil sur la PREMIÈRE moitié, mesure le kappa sur la SECONDE.

    Rend {"seuil": …, "kappa": …, "utilisable": …}. Un juge sous l'exigence n'est pas utilisable.
    """
    raise NotImplementedError
