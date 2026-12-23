"""Deux prompts, les mêmes cas : seuls les cas qui changent de camp apportent une information."""
from math import comb


def probabilite(gagnes, perdus):
    """Si le changement ne valait rien, chaque cas basculerait à pile ou face."""
    n = gagnes + perdus
    return min(1, 2 * sum(comb(n, k) for k in range(min(gagnes, perdus) + 1)) / 2 ** n)


for gagnes, perdus in ((3, 0), (5, 0), (6, 0), (5, 1), (8, 2), (9, 2), (18, 2)):
    p = probabilite(gagnes, perdus)
    print(f"{gagnes:2} gagnés, {perdus} perdus : p = {p:.4f}  {'convaincant' if p <= 0.05 else 'peut être un hasard'}")
