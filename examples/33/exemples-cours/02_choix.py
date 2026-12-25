"""Choisir entre trois architectures avec des poids. Puis la vraie question : le gagnant change-t-il si l'on bouge un poids ?"""
NOTES = {"API hébergée": {"qualité": 9, "coût": 4, "données chez nous": 2, "exploitation": 9},      # Notes sur 10, données par l'équipe : à défendre.
         "modèle local": {"qualité": 6, "coût": 7, "données chez nous": 10, "exploitation": 4},
         "hybride": {"qualité": 8, "coût": 6, "données chez nous": 7, "exploitation": 3}}
POIDS = {"qualité": 4, "coût": 2, "données chez nous": 3, "exploitation": 2}


def total(option, poids):
    return sum(NOTES[option][c] * p for c, p in poids.items()) / sum(poids.values())


def gagnant(poids):
    return max(NOTES, key=lambda o: total(o, poids))


def bascules():
    """Le plus petit changement d'un seul poids qui change le gagnant."""
    base, r = gagnant(POIDS), {}
    for c in POIDS:
        for p in sorted(range(11), key=lambda p: abs(p - POIDS[c])):
            if gagnant(POIDS | {c: p}) != base:
                r[c] = (p, gagnant(POIDS | {c: p}))
                break
    return r


if __name__ == "__main__":
    for o in NOTES:
        print(f"{o:14}{total(o, POIDS):5.2f}")
    print(f"gagnant : {gagnant(POIDS)}")
    for c, (p, o) in bascules().items():
        print(f"si « {c} » passe de {POIDS[c]} à {p} : {o}")
