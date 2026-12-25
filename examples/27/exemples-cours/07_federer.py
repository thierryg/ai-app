"""Trois sites apprennent ensemble sans se montrer leurs données : moyenne fédérée (FedAvg).

    python3 07_federer.py
Chaque site cherche la droite y = a x + b. Le site C a vu un autre monde.
"""
import random


def donnees(alea, a, b, bas, haut, n):
    return [(x, a * x + b + alea.gauss(0, 0.2)) for x in (alea.uniform(bas, haut) for _ in range(n))]


def apprendre(modele, points, tours=20, pas=0.02):
    a, b = modele
    for _ in range(tours):
        ga = sum(2 * (a * x + b - y) * x for x, y in points) / len(points)
        gb = sum(2 * (a * x + b - y) for x, y in points) / len(points)
        a, b = a - pas * ga, b - pas * gb
    return a, b


def erreur(modele, points):
    return sum(abs(modele[0] * x + modele[1] - y) for x, y in points) / len(points)


def federer(sites, manches=60):
    modele, total = (0.0, 0.0), sum(map(len, sites))
    for _ in range(manches):                                       # Seuls les deux nombres du modèle voyagent, jamais les points.
        locaux = [(apprendre(modele, s), len(s)) for s in sites]
        modele = tuple(sum(m[i] * n for m, n in locaux) / total for i in (0, 1))
    return modele


if __name__ == "__main__":
    alea = random.Random(27)
    A, B = donnees(alea, 2, 1, 0, 1, 8), donnees(alea, 2, 1, 1, 4, 40)
    C = donnees(alea, -1, 5, 0, 4, 40)
    essai = donnees(alea, 2, 1, 0, 4, 200)
    seul, ensemble = apprendre((0.0, 0.0), A, 1200), federer([A, B])
    print(f"A seul, qui n'a vu que 0 à 1   y = {seul[0]:.2f} x + {seul[1]:.2f}   erreur {erreur(seul, essai):.2f}")
    print(f"A et B, fédérés                y = {ensemble[0]:.2f} x + {ensemble[1]:.2f}   erreur {erreur(ensemble, essai):.2f}")
    trois = federer([A, B, C])
    print(f"avec C, qui vit autrement      y = {trois[0]:.2f} x + {trois[1]:.2f}   erreur {erreur(trois, essai):.2f}")
