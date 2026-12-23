"""Température, top-k et top-p : trois façons de déformer la même distribution."""
import math

MOTS = ["redémarrer", "arrêter", "surveiller", "supprimer", "chanter"]
SCORES = [3.0, 2.0, 1.0, 0.0, -2.0]


def distribution(scores, temperature=1.0, top_k=0, top_p=1.0):
    if temperature == 0:                                   # Choix glouton : toujours le meilleur.
        return [float(i == scores.index(max(scores))) for i in range(len(scores))]
    exposants = [math.exp((s - max(scores)) / temperature) for s in scores]
    p = [e / sum(exposants) for e in exposants]
    ordre = sorted(range(len(p)), key=lambda i: (-p[i], i))
    if top_k:
        ordre = ordre[:top_k]
    total, gardes = 0.0, []
    masse = sum(p[i] for i in ordre)
    for i in ordre:                                        # Le plus petit groupe qui atteint top_p.
        gardes.append(i)
        total += p[i] / masse
        if total >= top_p:
            break
    reste = sum(p[i] for i in gardes)
    return [p[i] / reste if i in gardes else 0.0 for i in range(len(p))]


if __name__ == "__main__":
    print(" " * 22 + "".join(f"{m:>12}" for m in MOTS))
    for nom, reglage in (("température 1", {}), ("température 0,5", {"temperature": 0.5}), ("température 2", {"temperature": 2}),
                         ("température 0", {"temperature": 0}), ("top-k 2", {"top_k": 2}), ("top-p 0,9", {"top_p": 0.9})):
        print(f"{nom:<22}" + "".join(f"{x:>12.1%}" for x in distribution(SCORES, **reglage)))
