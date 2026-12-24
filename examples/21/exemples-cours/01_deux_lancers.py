"""La même application, le même jeu, deux scores. Qu'est-ce qui a changé ? Rien."""
import random

random.seed(21)
CAS, VRAIE_QUALITE = 20, 0.80                       # Chaque réponse est bonne huit fois sur dix.
scores = [sum(random.random() < VRAIE_QUALITE for _ in range(CAS)) for _ in range(1000)]
print("dix évaluations de suite :", *scores[:10])
print(f"la moins bonne : {min(scores)}/20, la meilleure : {max(scores)}/20")
ecarts = [abs(a - b) for a, b in zip(scores[::2], scores[1::2])]
print(f"deux évaluations de la MÊME version diffèrent de 3 cas ou plus : {sum(e >= 3 for e in ecarts) / len(ecarts):.0%} du temps")
