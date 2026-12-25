"""Poser un seuil, et compter ce qu'il coûte. Une série est une liste de (valeur, en_panne)."""


def compter(serie, seuil):
    """Les quatre cases : pannes vues, pannes manquées, fausses alertes, calmes."""
    r = {"vues": 0, "manquees": 0, "fausses": 0, "calmes": 0}
    # À FAIRE
    return r


def precision(c):
    """Quand il sonne, a-t-il raison ?"""
    return c["vues"] / (c["vues"] + c["fausses"])                  # À FAIRE : et s'il ne sonne jamais ?


def rappel(c):
    """Quand il y a une panne, sonne-t-il ?"""
    return None                                                    # À FAIRE


def choisir(serie, fausses_au_plus):
    """Le seuil qui voit le plus de pannes, sans dépasser ce que l'équipe supporte. À égalité, le moins bruyant, puis le plus haut."""
    return max(v for v, _ in serie)                                # À FAIRE
