"""Interpréter la réponse de l'API d'une forge pour un dépôt."""


def interpreter(code, corps, depot_attendu):
    """Renvoie (état, détail). États : « vivant », « archivé », « déplacé », « introuvable », « inconnu »."""
    # Version de départ : tout ce qui n'est pas 200 est déclaré mort. C'est l'erreur à corriger.
    if code != 200:
        return "introuvable", ""
    return "vivant", ""
