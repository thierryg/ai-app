CACHE = {}


def traduire(texte, langue, moteur):
    cle = (texte, langue)
    if cle not in CACHE:
        CACHE[cle] = moteur(texte, langue)
    return CACHE[cle]
