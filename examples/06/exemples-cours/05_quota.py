"""Un quota de 60 requêtes par minute, 40 clients au même instant : trois façons d'insister."""
import heapq
import random

DEBIT, RESERVE = 1.0, 10            # Un droit par seconde, dix au plus en réserve.


def simuler(attendre, clients=40, graine=1):
    random.seed(graine)
    droits, instant, envoyees, dernier = RESERVE, 0.0, 0, 0.0
    file = [(0.0, client, 1) for client in range(clients)]
    while file:
        t, client, essai = heapq.heappop(file)
        droits = min(RESERVE, droits + (t - instant) * DEBIT)
        instant, envoyees = t, envoyees + 1
        if droits >= 1:
            droits, dernier = droits - 1, t
        else:
            minimum = (1 - droits) / DEBIT      # Ce que le serveur annonce dans Retry-After.
            heapq.heappush(file, (t + attendre(essai, minimum), client, essai + 1))
    return envoyees, dernier


for nom, attendre in (
        ("insister tous les 100 ms", lambda essai, minimum: 0.1),
        ("suivre Retry-After, tous ensemble", lambda essai, minimum: minimum),
        ("Retry-After, puis hasard qui double", lambda essai, minimum: minimum + random.uniform(0, 2 ** essai))):
    envoyees, duree = simuler(attendre)
    print(f"{nom:36} {envoyees:6} requêtes envoyées, tout servi en {duree:5.1f} s")
