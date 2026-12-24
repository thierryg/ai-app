"""Une question double : un seul vecteur tombe entre les deux sujets, deux recherches les trouvent tous les deux.

Les vecteurs sont dessinés à la main, en deux dimensions : l'axe 1 est « vol de poste », l'axe 2 « téléphone perdu ».
"""
import math

FRAGMENTS = {"vol du poste": (0.98, 0.10), "téléphone perdu": (0.10, 0.98), "panne d'un poste": (0.75, 0.35),
             "matériel, généralités": (0.70, 0.62), "accueil du support": (0.60, 0.68)}


def cosinus(a, b):
    return math.sumprod(a, b) / (math.hypot(*a) * math.hypot(*b))


def chercher(vecteur, k):
    return sorted(FRAGMENTS, key=lambda f: -cosinus(vecteur, FRAGMENTS[f]))[:k]


double = (0.7, 0.7)
print("une seule recherche :", chercher(double, 2))
listes = [chercher((1, 0), 2), chercher((0, 1), 2)]
print("deux recherches     :", *listes)
print("à tour de rôle      :", list(dict.fromkeys(f for rang in zip(*listes) for f in rang))[:2])
