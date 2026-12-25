"""Poser un seuil, et compter ce qu'il coûte. Une série est une liste de (valeur, en_panne)."""


def compter(serie, seuil):
    """Les quatre cases : pannes vues, pannes manquées, fausses alertes, calmes."""
    r = {"vues": 0, "manquees": 0, "fausses": 0, "calmes": 0}
    for valeur, panne in serie:
        alerte = valeur > seuil
        r["vues" if alerte and panne else "manquees" if panne else "fausses" if alerte else "calmes"] += 1
    return r


def precision(c):
    """Quand il sonne, a-t-il raison ? None s'il ne sonne jamais : 0/0 n'est ni bon ni mauvais."""
    alertes = c["vues"] + c["fausses"]
    return c["vues"] / alertes if alertes else None


def rappel(c):
    """Quand il y a une panne, sonne-t-il ? None s'il n'y a pas eu de panne."""
    pannes = c["vues"] + c["manquees"]
    return c["vues"] / pannes if pannes else None


def choisir(serie, fausses_au_plus):
    """Le seuil qui voit le plus de pannes, sans dépasser ce que l'équipe supporte. À égalité, le moins bruyant, puis le plus haut."""
    essais = [(c["vues"], -c["fausses"], s) for s in sorted({v for v, _ in serie}) if (c := compter(serie, s))["fausses"] <= fausses_au_plus]
    vues, _, seuil = max(essais)
    return seuil if vues else None                                 # Il n'existe pas toujours de bon seuil. Il faut savoir le dire.
