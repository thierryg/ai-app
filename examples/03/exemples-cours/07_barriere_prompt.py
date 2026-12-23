"""Ce que change un LLM : la même demande donne des réponses variables, un test unique ne suffit plus."""
import random

CAS = 40          # Questions du jeu d'évaluation.
SEUIL = 0.85      # Part minimale de réponses correctes.


def repondre(qualite, hasard):
    """Modèle simulé : juste avec la probabilité « qualite »."""
    return hasard.random() < qualite


def un_seul_test(qualite, hasard):
    return repondre(qualite, hasard)


def barriere(qualite, hasard):
    return sum(repondre(qualite, hasard) for _ in range(CAS)) / CAS >= SEUIL


if __name__ == "__main__":
    print("part des livraisons acceptées, sur 10 000 essais")
    print(f"{'prompt':<20}{'un seul test':>14}{'40 questions':>15}")
    for nom, qualite in (("bon, 95 % juste", 0.95), ("dégradé, 70 % juste", 0.70)):
        h = random.Random(3)
        seul = sum(un_seul_test(qualite, h) for _ in range(10_000)) / 10_000
        jeu = sum(barriere(qualite, h) for _ in range(10_000)) / 10_000
        print(f"{nom:<20}{seul:>14.0%}{jeu:>15.0%}")
