"""IVF : ranger les vecteurs par quartiers, puis ne visiter que les plus proches. Sur le corpus réel, en Python pur."""
import math
import random

from corpus import vecteurs

QUARTIERS = 10


def moyenne(groupe):
    somme = [math.fsum(c) for c in zip(*groupe)]
    longueur = math.hypot(*somme)
    return [x / longueur for x in somme]


def ranger(points, tours=8):
    """k-moyennes : chacun rejoint le centre le plus proche, puis chaque centre rejoint le milieu des siens."""
    centres = random.Random(3).sample(points, QUARTIERS)
    for _ in range(tours):
        listes = [[] for _ in centres]
        for i, p in enumerate(points):
            listes[max(range(QUARTIERS), key=lambda c: math.sumprod(p, centres[c]))].append(i)
        centres = [moyenne([points[i] for i in liste]) if liste else centre for liste, centre in zip(listes, centres)]
    return centres, listes


points, questions = vecteurs("corpus"), vecteurs("questions")
centres, listes = ranger(points)
print("taille des quartiers :", sorted(map(len, listes), reverse=True))
exacts = [set(sorted(range(len(points)), key=lambda i: -math.sumprod(q, points[i]))[:5]) for q in questions]
print("quartiers visités   vecteurs comparés   rappel à 5")
for visites in (1, 2, 4, QUARTIERS):
    compares = bons = 0
    for q, exact in zip(questions, exacts):
        proches = sorted(range(QUARTIERS), key=lambda c: -math.sumprod(q, centres[c]))[:visites]
        candidats = [i for c in proches for i in listes[c]]
        compares += len(candidats)
        bons += len(exact & set(sorted(candidats, key=lambda i: -math.sumprod(q, points[i]))[:5]))
    print(f"{visites:>17}{compares / len(questions):>20.0f}{bons / 5 / len(questions):>13.2f}")
