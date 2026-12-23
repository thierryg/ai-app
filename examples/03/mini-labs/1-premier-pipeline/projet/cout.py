"""Coût d'un appel de modèle, en millionièmes d'euro, pour éviter les erreurs d'arrondi."""


def cout(jetons_entree, jetons_sortie, prix_entree, prix_sortie):
    """Les prix sont donnés en euros par million de jetons."""
    if jetons_entree < 0 or jetons_sortie < 0:
        raise ValueError("un nombre de jetons ne peut pas être négatif")
    return jetons_entree * prix_entree + jetons_sortie * prix_sortie
