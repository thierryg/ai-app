"""Réduire un journal de changements : garder l'état actuel, puis les lignes récentes s'il reste de la place."""


def etat_actuel(journal):
    """« journal » : couples (sujet, valeur), du plus ancien au plus récent. Seule la dernière valeur compte."""
    etat = {}
    for sujet, valeur in journal:
        etat.pop(sujet, None)       # Réinsérer place le sujet à la fin : l'ordre suit le dernier changement.
        etat[sujet] = valeur
    return etat


def compresser(journal, budget, compter):
    """Renvoie (lignes gardées, sujets écartés). Une ligne n'est jamais coupée, un oubli n'est jamais caché."""
    gardees, ecartes = [], []
    for sujet, valeur in reversed(etat_actuel(journal).items()):
        ligne = f"{sujet} : {valeur}"
        if compter(ligne) <= budget:
            budget -= compter(ligne)
            gardees.append(ligne)
        else:
            ecartes.append(sujet)
    return gardees[::-1], ecartes
