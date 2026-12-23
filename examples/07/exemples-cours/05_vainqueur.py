"""La malédiction du vainqueur : essayer beaucoup de prompts identiques fait « trouver » un bon prompt."""
import random
import statistics

random.seed(3)
VRAI, CAS = 0.75, 30        # Tous les prompts ont le même vrai taux de réussite.


def noter():
    return sum(random.random() < VRAI for _ in range(CAS)) / CAS


print("candidats   meilleur score observé   même prompt, nouveaux cas")
for candidats in (1, 5, 20, 100):
    observes = [max(noter() for _ in range(candidats)) for _ in range(2000)]
    print(f"{candidats:9} {statistics.mean(observes):24.0%} {statistics.mean(noter() for _ in range(2000)):27.0%}")
