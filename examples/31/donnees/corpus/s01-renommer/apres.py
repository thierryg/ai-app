def aire(largeur, hauteur):
    return largeur * hauteur


def murs(pieces):
    return sum(aire(largeur, hauteur) for largeur, hauteur in pieces)
