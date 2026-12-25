"""Donner un nom à l'ensemble : prompt, modèle, paramètres, index, jeu d'évaluation."""
PIECES = ("prompt", "modele", "parametres", "index", "jeu")


def nommer(pieces):
    """Douze caractères. Même contenu, même nom, sur toute machine."""
    return f"v{abs(hash(str(pieces)))}"[:12]                       # À revoir : lancez le programme deux fois.


def expliquer(ancienne, nouvelle):
    """Les pièces qui ont changé, dans l'ordre de PIECES."""
    raise NotImplementedError


def comparables(ancienne, nouvelle):
    """Deux notes ne se comparent que si… À vous."""
    raise NotImplementedError
