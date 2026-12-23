"""Lire un classement : l'écart entre deux modèles dépasse-t-il le hasard ?"""
import math


def marge(taux, questions):
    """Demi-largeur de l'intervalle à 95 %, en points."""
    return 196 * math.sqrt(taux * (1 - taux) / questions)


def parametres(vocabulaire, largeur, couches, tetes, tetes_kv, interne):
    kv = largeur // tetes * tetes_kv
    attention = 2 * largeur * largeur + 2 * largeur * kv        # Q et sortie, puis K et V.
    reflexion = 3 * largeur * interne                           # Trois matrices, sans biais.
    return vocabulaire * largeur + couches * (attention + reflexion + 2 * largeur) + largeur


if __name__ == "__main__":
    print("questions   réussite 80 %   réussite 95 %")
    for n in (100, 500, 1205, 10000):
        print(f"{n:>9}{marge(0.80, n):>12.1f} pts{marge(0.95, n):>12.1f} pts")
    total = parametres(49152, 576, 30, 9, 3, 1536)
    print("\nSmolLM2-135M recalculé :", f"{total:,}".replace(",", " "), "paramètres")
