"""Lot figé contre lot continu : combien d'étapes pour les mêmes demandes ?"""

LONGUEURS = [2, 9, 3, 8, 2, 2, 3, 7]           # Jetons à écrire pour chaque demande.


def fige(longueurs, places):
    """Le lot suivant attend la plus longue réponse du lot courant."""
    etapes, fins = 0, []
    for i in range(0, len(longueurs), places):
        lot = longueurs[i:i + places]
        fins += [etapes + max(lot)] * len(lot)
        etapes += max(lot)
    return etapes, fins


def continu(longueurs, places):
    """Dès qu'une place se libère, la demande suivante la prend."""
    attente, actives, etapes, fins = list(enumerate(longueurs)), {}, 0, {}
    while attente or actives:
        while attente and len(actives) < places:
            numero, reste = attente.pop(0)
            actives[numero] = reste
        etapes += 1
        for numero in list(actives):
            actives[numero] -= 1
            if not actives[numero]:
                fins[numero] = etapes
                del actives[numero]
    return etapes, [fins[i] for i in range(len(longueurs))]


if __name__ == "__main__":
    for nom, methode in (("figé", fige), ("continu", continu)):
        etapes, fins = methode(LONGUEURS, 4)
        occupation = sum(LONGUEURS) / (etapes * 4)
        print(f"{nom:<8} {etapes:>2} étapes, attente moyenne {sum(fins) / len(fins):.1f}, places utiles {occupation:.0%}")
