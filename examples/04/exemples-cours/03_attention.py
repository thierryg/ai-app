"""L'attention sur trois jetons, avec des nombres que l'on peut refaire sur papier."""
import math

JETONS = ["le", "serveur", "redémarre"]
Q = [[1, 0], [0, 1], [1, 1]]      # Ce que chaque jeton cherche.
K = [[1, 0], [0, 1], [1, 1]]      # Ce que chaque jeton annonce.
V = [[1, 0], [0, 2], [3, 1]]      # Ce que chaque jeton transmet.


def softmax(scores):
    exposants = [math.exp(s - max(scores)) for s in scores]
    return [e / sum(exposants) for e in exposants]


def attention(q, k, v, masque=True):
    poids = []
    for i, requete in enumerate(q):
        scores = [sum(a * b for a, b in zip(requete, cle)) / math.sqrt(len(cle)) for cle in k]
        if masque:                 # Un jeton ne voit pas ceux qui le suivent.
            scores = [s if j <= i else -math.inf for j, s in enumerate(scores)]
        poids.append(softmax(scores))
    sortie = [[sum(p * ligne[c] for p, ligne in zip(rang, v)) for c in range(len(v[0]))] for rang in poids]
    return poids, sortie


if __name__ == "__main__":
    poids, sortie = attention(Q, K, V)
    for jeton, p, s in zip(JETONS, poids, sortie):
        print(f"{jeton:<10} poids {[round(x, 3) for x in p]}  sortie {[round(x, 3) for x in s]}")
