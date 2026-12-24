"""Mini-lab 1, corrigé."""
import math

K1, B = 1.2, 0.75


def rarete(presents, nombre):
    return math.log(1 + (nombre - presents + 0.5) / (presents + 0.5))


def score(question, document, documents):
    moyenne = sum(len(d.split()) for d in documents) / len(documents)
    mots, total = document.split(), 0
    for mot in set(question.split()):
        n = mots.count(mot)
        presents = sum(mot in d.split() for d in documents)
        total += rarete(presents, len(documents)) * n * (K1 + 1) / (n + K1 * (1 - B + B * len(mots) / moyenne))
    return total


if __name__ == "__main__":
    documents = ["redémarrer le serveur web", "le serveur de courrier est lent", "le badge est perdu"]
    for d in documents:
        print(f"{score('serveur lent', d, documents):.3f}  {d}")
