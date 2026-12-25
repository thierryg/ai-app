"""« Je vais plus vite avec l'IA. » Comment le savoir ? Trois façons de mesurer la même équipe, simulée."""
import random
import statistics

VRAI = 1.10                                                    # Dans ce monde simulé, l'outil RALENTIT de 10 %.
hasard = random.Random(31)
taches = [hasard.lognormvariate(4, 0.8) for _ in range(2000)]  # Des minutes, très inégales d'une tâche à l'autre.

print("ressenti              « 20 % plus vite »  (une opinion ne contient pas de chronomètre)")

# Chacun choisit : il garde l'outil pour les tâches simples.
avec = [t * VRAI for t in taches if t < 60]
sans = [t for t in taches if t >= 60]
print(f"comparer au choix     {statistics.mean(avec) / statistics.mean(sans) - 1:+.0%}  (les tâches simples sont avec l'outil)")


def tirage(n, graine):
    h = random.Random(graine)
    a, s = [], []
    for t in h.sample(taches, n):
        (a if h.random() < 0.5 else s).append(t)
    return statistics.geometric_mean([t * VRAI for t in a]) / statistics.geometric_mean(s) - 1


for n in (20, 246, 2000):
    essais = sorted(tirage(n, g) for g in range(400))
    print(f"tirage au sort, {n:4} tâches   {statistics.median(essais):+.0%}  (19 fois sur 20, entre {essais[10]:+.0%} et {essais[389]:+.0%})")
