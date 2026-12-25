"""Mini-lab 3, corrigé."""
import math


def meilleur_moment(validation, patience=2, gain=0.01):
    garde = 0
    for i, perte in enumerate(validation):
        if perte <= validation[garde] - gain:
            garde = i
        elif i - garde >= patience:
            break
    return garde


def diagnostic(entrainement, validation, gain=0.01):
    if not all(map(math.isfinite, [*entrainement, *validation])) or entrainement[-1] > entrainement[0]:
        return "instable"
    if len(validation) > 1 and all(c[-2] - c[-1] >= gain for c in (entrainement, validation)):
        return "sous-apprentissage"
    if validation[-1] - min(validation) >= gain and entrainement[-1] < entrainement[validation.index(min(validation))]:
        return "surapprentissage"
    return "bon"


def suspecte(entrainement, validation, ratio=1.5):
    return validation[-1] < 0.02 and validation[-1] < ratio * entrainement[-1]
