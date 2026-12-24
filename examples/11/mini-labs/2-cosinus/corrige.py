"""Mini-lab 2, corrigé."""
import math


def cosinus(a, b):
    return math.sumprod(a, b) / (math.hypot(*a) * math.hypot(*b))


def classer(question, textes):
    return sorted(textes, key=lambda nom: cosinus(question, textes[nom]), reverse=True)


def preparer(textes):
    """Diviser une fois pour toutes à l'indexation : la recherche n'a plus que des multiplications à faire."""
    return {nom: [x / math.hypot(*v) for x in v] for nom, v in textes.items()}


if __name__ == "__main__":
    question, textes = [2, 1], {"note courte": [0.4, 0.2], "long rapport": [3, 6], "page moyenne": [2, 0.2]}
    print(f"{'':<14}{'longueur':>9}{'produit':>9}{'cosinus':>9}")
    for nom, v in textes.items():
        print(f"{nom:<14}{math.hypot(*v):>9.2f}{math.sumprod(question, v):>9.2f}{cosinus(question, v):>9.2f}")
