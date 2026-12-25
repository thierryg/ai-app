"""Une version est moins bonne qu'une autre : quelle pièce est coupable ?

    python3 accuser.py BONNE MAUVAISE

On part de la bonne version, et l'on y met UNE pièce de la mauvaise à la fois. Même jeu pour toutes : celui de la bonne.
"""
import sys

from commun import differences, ecrire_version, lire_version
from evaluer import evaluer


def main():
    bonne, mauvaise = sys.argv[1:3]
    a, b = lire_version(bonne), lire_version(mauvaise)
    pieces = [p for p in differences(a, b) if p != "jeu"]
    reference = evaluer(bonne)["justes"]
    print(f"{'bonne version':28} {reference} justes")
    pertes = {}
    for p in pieces:
        v = ecrire_version(a["pieces"] | {p: b["pieces"][p]}, message=f"accuser : {p}")
        pertes[p] = reference - evaluer(v, bonne)["justes"]
        print(f"{'+ ' + p + ' de la mauvaise':28} {reference - pertes[p]} justes")
    total = reference - evaluer(mauvaise, bonne)["justes"]
    print(f"{'mauvaise version':28} {reference - total} justes")
    if not pieces or total <= 0:
        print("aucune pièce n'explique une baisse : regardez le fournisseur, ou les questions posées")
    elif max(pertes.values()) > 0:
        print("à examiner d'abord :", max(pertes, key=pertes.get))
    else:
        print("aucune pièce seule n'est coupable : essayez-les par deux")


if __name__ == "__main__":
    main()
