CACHE = {}


def traduire(texte, langue, moteur):
    if texte in CACHE:
        return CACHE[texte]
    resultat = moteur(texte, langue)
    CACHE[texte] = resultat
    return resultat
