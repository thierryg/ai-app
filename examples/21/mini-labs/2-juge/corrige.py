"""Étalonner un juge : il note de 1 à 5, l'humain dit « acceptable » ou non. À partir de quelle note accepter ?"""


def kappa(humains, juges):
    n = len(humains)
    accord = sum(h == j for h, j in zip(humains, juges)) / n
    h, j = sum(humains) / n, sum(juges) / n
    hasard = h * j + (1 - h) * (1 - j)
    return None if hasard == 1 else (accord - hasard) / (1 - hasard)


def choisir_seuil(notes, humains):
    scores = {seuil: kappa(humains, [n >= seuil for n in notes]) for seuil in (2, 3, 4, 5)}
    connus = [(k, seuil) for seuil, k in scores.items() if k is not None]
    return max(connus)[1] if connus else None            # À égalité de kappa, le tuple compare le seuil : le plus sévère gagne.


def etalonner(notes, humains, exige=0.6):
    milieu = len(notes) // 2
    seuil = choisir_seuil(notes[:milieu], humains[:milieu])
    k = None if seuil is None else kappa(humains[milieu:], [n >= seuil for n in notes[milieu:]])
    return {"seuil": seuil, "kappa": k, "utilisable": k is not None and k >= exige}
