"""Un écart, un intervalle, une décision. avant[i] et apres[i] sont les résultats (0 ou 1) du MÊME cas i."""


def intervalle(avant, apres):
    """Rend (écart moyen, borne basse, borne haute) à 95 %, en comparant cas par cas."""
    ecart = sum(apres) / len(apres) - sum(avant) / len(avant)
    return ecart, ecart, ecart                           # À compléter : écart ± 1,96 × erreur type.


def decision(avant, apres, marge=0.05):
    """« meilleur », « pas pire », « pire » ou « on ne sait pas ». La marge est la baisse que l'on accepte."""
    raise NotImplementedError


def cas_utiles(ecart, changements):
    """Nombre de cas pour voir « ecart » huit fois sur dix. changements : part des cas dont le résultat change."""
    raise NotImplementedError
