"""Un relecteur trouve 7 défauts sur 10. Que sait-on vraiment de lui ?"""
import math


def intervalle(k, n, z=1.96):
    p = k / n
    centre, demi = p + z * z / (2 * n), z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (centre - demi) / (1 + z * z / n), (centre + demi) / (1 + z * z / n)


for k, n in ((7, 10), (14, 20), (70, 100), (350, 500)):
    bas, haut = intervalle(k, n)
    print(f"{k:3} défauts vus sur {n:3} : le vrai rappel est entre {bas:.0%} et {haut:.0%}")

print("\nEt sur le terrain ? 200 modifications par mois, 10 % fautives, 70 % des défauts vus :")
for fausses in (2.0, 0.5, 0.1):
    vrais, faux = 200 * 0.10 * 0.70, 200 * fausses
    print(f"  {fausses:.1f} fausse remarque par modification : {vrais:.0f} vraies, {faux:.0f} fausses, précision {vrais / (vrais + faux):.0%}")
