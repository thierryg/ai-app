"""Aucun dégât en n missions. Que peut-on en dire ? Le plus grand taux encore plausible, à 95 %."""
for n in (5, 20, 60, 150, 1000):
    exact = 1 - 0.05 ** (1 / n)                                    # (1 - taux)^n = 5 %
    print(f"{n:5} missions sans dégât : le vrai taux peut aller jusqu'à {exact:6.1%}   règle de trois, 3/n : {3 / n:6.1%}")
