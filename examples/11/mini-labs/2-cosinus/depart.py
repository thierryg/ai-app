"""Mini-lab 2 : cosinus ou produit scalaire ? Ce code rend le produit. Le texte le plus long gagne presque toujours."""
import math


def classer(question, textes):
    """textes : {nom: vecteur}. Rend les noms, du plus proche au moins proche, selon la direction seulement."""
    return sorted(textes, key=lambda nom: math.sumprod(question, textes[nom]), reverse=True)


def preparer(textes):
    """Rend des vecteurs tels que le simple produit scalaire donne le même ordre que le cosinus."""
    raise NotImplementedError("à compléter")
