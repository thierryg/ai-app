"""Les entrées ont-elles changé ? Deux mesures, et trois pièges."""
import bisect
import math
import random

import chemins  # noqa: F401
from prevoir import psi

alea = random.Random(5)


def tirer(n, decalage=0.0):
    return [alea.gauss(50 + decalage, 15) for _ in range(n)]


def ks(a, b):
    """Kolmogorov-Smirnov : le plus grand écart entre les deux courbes « part des valeurs sous x », et sa p-valeur approchée."""
    a, b = sorted(a), sorted(b)
    d = max(abs(bisect.bisect_right(a, x) / len(a) - bisect.bisect_right(b, x) / len(b)) for x in a + b)
    n = math.sqrt(len(a) * len(b) / (len(a) + len(b)))
    t = (n + 0.12 + 0.11 / n) * d
    return d, min(1.0, max(0.0, 2 * sum((-1) ** (k - 1) * math.exp(-2 * k * k * t * t) for k in range(1, 101)))) if t > 0.2 else 1.0


def mesurer_psi(reference, courant):
    r = sorted(reference)
    bornes = [r[len(r) * k // 10] for k in range(1, 10)]
    comptes = [[0] * 10, [0] * 10]
    for c, valeurs in zip(comptes, (reference, courant)):
        for v in valeurs:
            c[bisect.bisect_left(bornes, v)] += 1
    return psi([c / len(reference) for c in comptes[0]], comptes[1])


print("décalage    n       PSI    écart KS   p-valeur")
for decalage, n in ((0, 500), (1, 500), (1, 50_000), (10, 500), (10, 30)):
    reference, courant = tirer(max(n, 500)), tirer(n)
    courant = [v + decalage for v in courant]
    d, p = ks(reference, courant)
    print(f"{decalage:5} pts{n:8}{mesurer_psi(reference, courant):9.3f}{d:10.3f}{p:12.1e}")

fausses = 0
for _ in range(30):                                    # Trente jours calmes, vingt variables surveillées, seuil 5 %.
    fausses += sum(ks(tirer(200), tirer(200))[1] < 0.05 for _ in range(20))
print(f"\nrien n'a changé, 30 jours × 20 variables : {fausses} alertes")
