"""Combien de questions avant de juger un canari ? Trop tôt, le hasard décide. Trop tard, tout le monde a souffert.

La règle du relais : dès que le canari a reçu MINIMUM questions, on l'arrête s'il échoue 10 points de plus que l'ancienne.
"""
import random


def essai(alea, ancien, nouveau, minimum, part=0.10, total=5000):
    """Rend le nombre de questions du canari avant l'arrêt, ou None s'il va au bout."""
    n = r = n0 = r0 = 0
    for _ in range(total):
        if alea.random() < part:
            n, r = n + 1, r + (alea.random() < nouveau)
        else:
            n0, r0 = n0 + 1, r0 + (alea.random() < ancien)
        if n >= minimum and n0 and r / n > r0 / n0 + 0.10:
            return n
    return None


alea = random.Random(28)
print("minimum   aussi bonne : arrêtée à tort    pire (27 → 50 %) : arrêtée   après")
for minimum in (20, 50, 100, 200):
    tort = [essai(alea, 0.27, 0.27, minimum) for _ in range(400)]
    vrai = [essai(alea, 0.27, 0.50, minimum) for _ in range(400)]
    vus = sorted(v for v in vrai if v)
    print(f"{minimum:7} {sum(t is not None for t in tort) / 4:27.0f} % {len(vus) / 4:24.0f} %   {vus[len(vus) // 2]:4} questions")
