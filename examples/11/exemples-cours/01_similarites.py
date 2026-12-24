"""Trois façons de comparer deux vecteurs. Elles ne classent pas pareil, sauf si les longueurs valent 1."""
import math

QUESTION = (3, 1)
TEXTES = {"court, bon sujet": (0.6, 0.2), "long, sujet voisin": (5, 5), "moyen, autre sujet": (0.5, 3)}


def produit(a, b):
    return sum(x * y for x, y in zip(a, b))


def cosinus(a, b):
    return produit(a, b) / math.hypot(*a) / math.hypot(*b)


def norme_1(v):
    return tuple(x / math.hypot(*v) for x in v)


def classement(mesure, inverse=True):
    return sorted(TEXTES, key=lambda t: mesure(QUESTION, TEXTES[t]), reverse=inverse)


print(f"{'':<20}{'produit':>9}{'cosinus':>9}{'distance':>9}")
for nom, v in TEXTES.items():
    print(f"{nom:<20}{produit(QUESTION, v):>9.2f}{cosinus(QUESTION, v):>9.2f}{math.dist(QUESTION, v):>9.2f}")
print("premier au produit  :", classement(produit)[0])
print("premier au cosinus  :", classement(cosinus)[0])
print("premier à distance  :", classement(math.dist, inverse=False)[0])

print("\nAprès normalisation, les trois se déduisent l'une de l'autre :")
q = norme_1(QUESTION)
for nom, v in TEXTES.items():
    v = norme_1(v)
    print(f"{nom:<20}produit {produit(q, v):.3f}   distance² {math.dist(q, v) ** 2:.3f}   2 - 2 × produit {2 - 2 * produit(q, v):.3f}")
