def compter(mots):
    """Nombre d'apparitions de chaque mot."""
    comptes = {}
    for mot in mots:
        comptes[mot] = comptes.get(mot, 0) + 1
    return comptes
