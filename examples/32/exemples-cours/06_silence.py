"""Combien de silence attendre avant de répondre ? python3 06_silence.py"""
import random


def essai(seuil, hasard, questions=2000):
    """Chaque question contient des hésitations. Une hésitation plus longue que le seuil : on coupe la personne."""
    coupees = 0
    for _ in range(questions):
        pauses = [hasard.lognormvariate(5.6, 0.6) for _ in range(hasard.randrange(4))]     # Médiane de 270 ms. Loi inventée pour l'exemple.
        coupees += any(p > seuil for p in pauses)
    return coupees / questions


if __name__ == "__main__":
    for seuil in (200, 400, 600, 800, 1200):
        print(f"attendre {seuil:4} ms : {essai(seuil, random.Random(1)):4.0%} des personnes coupées, et {seuil / 1000:.1f} s perdues à chaque tour")
