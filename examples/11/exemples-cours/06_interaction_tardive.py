"""Un vecteur par texte, ou un vecteur par mot ? L'interaction tardive de ColBERT, avec des vecteurs inventés à deux dimensions."""
import math

# Première dimension : le matériel. Seconde dimension : l'argent.
VECTEURS = {"disque": (1, 0), "serveur": (0.9, 0.2), "prix": (0, 1), "facture": (0.1, 0.9), "matin": (0.5, 0.5), "bureau": (0.6, 0.5)}
VECTEURS = {m: tuple(x / math.hypot(*v) for x in v) for m, v in VECTEURS.items()}
QUESTION = ["disque", "prix"]
TEXTES = {"un seul sujet flou": ["bureau", "matin", "bureau", "matin"], "les deux sujets précis": ["serveur", "disque", "facture"]}


def moyenne(mots):
    v = [sum(c) for c in zip(*(VECTEURS[m] for m in mots))]
    return [x / math.hypot(*v) for x in v]


def maxsim(question, texte, detail=False):
    """Chaque mot de la question cherche le mot du texte qui lui répond le mieux ; on additionne."""
    total = 0
    for q in question:
        score, mot = max((math.sumprod(VECTEURS[q], VECTEURS[m]), m) for m in texte)
        total += score
        if detail:
            print(f"    « {q} » trouve « {mot} » ({score:.2f})")
    return total


for nom, texte in TEXTES.items():
    print(f"{nom} : un vecteur {math.sumprod(moyenne(QUESTION), moyenne(texte)):.2f}, un vecteur par mot :")
    print(f"    total {maxsim(QUESTION, texte, detail=True):.2f}")
