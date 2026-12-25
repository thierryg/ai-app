TAUX = 0.2


def ttc(ht):
    return round(ht * (1 + TAUX), 2)


def tva(ht):
    return round(ht * TAUX, 2)
