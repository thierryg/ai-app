"""Le premier qui crie est-il le coupable ? Chaque service est relevé toutes les cinq minutes, mais pas au même instant."""
import random

CHAINE = ["base", "api", "boutique"]                               # La base tombe. L'api souffre une seconde après, la boutique deux.
de, premiers = random.Random(30), {s: 0 for s in CHAINE}

for _ in range(10_000):
    vus = {}
    for retard, s in enumerate(CHAINE):
        decalage = de.uniform(0, 300)                              # Son prochain relevé.
        vus[s] = decalage if decalage >= retard else decalage + 300
    premiers[min(vus, key=vus.get)] += 1
print("premier à crier :", ", ".join(f"{s} {n / 10_000:.0%}" for s, n in premiers.items()))
print("celui dont tous dépendent : base, 100 %")
