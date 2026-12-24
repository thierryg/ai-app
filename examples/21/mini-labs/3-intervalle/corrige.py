"""Un écart, un intervalle, une décision. avant[i] et apres[i] sont les résultats (0 ou 1) du MÊME cas i."""
import math


def intervalle(avant, apres):
    ecarts = [b - a for a, b in zip(avant, apres, strict=True)]
    n = len(ecarts)
    moyenne = sum(ecarts) / n
    erreur = math.sqrt(sum((e - moyenne) ** 2 for e in ecarts)) / n
    return moyenne, moyenne - 1.96 * erreur, moyenne + 1.96 * erreur


def decision(avant, apres, marge=0.05):
    _, bas, haut = intervalle(avant, apres)
    if haut < 0:
        return "pire"
    if bas > 0:
        return "meilleur"
    return "pas pire" if bas > -marge else "on ne sait pas"


def cas_utiles(ecart, changements):
    return math.ceil((1.96 + 0.84) ** 2 * (changements - ecart ** 2) / ecart ** 2)
