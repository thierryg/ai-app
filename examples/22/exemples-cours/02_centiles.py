"""Cent attentes : quatre-vingt-dix rapides, dix très lentes. Que dit la moyenne ? Et que perd-on en rangeant dans des cases ?"""
attentes = [0.4] * 90 + [6.0] * 10
bornes = [0.01 * 2**n for n in range(14)]                 # Les cases conseillées par OpenTelemetry : 0,01 ; 0,02 ; … ; 81,92.
cases = [sum(a <= b for a in attentes) for b in bornes]   # Chaque case compte tout ce qui est plus petit que sa borne.


def centile_exact(q):
    return sorted(attentes)[int(q * len(attentes)) - 1]


def centile_estime(q):
    """La méthode de Prometheus : trouver la case, puis supposer que les valeurs y sont réparties également."""
    rang = q * cases[-1]
    i = next(i for i, c in enumerate(cases) if c >= rang)
    bas, avant = (bornes[i - 1], cases[i - 1]) if i else (0, 0)
    return bas + (bornes[i] - bas) * (rang - avant) / (cases[i] - avant)


print(f"moyenne        {sum(attentes) / len(attentes):.2f} s    personne n'a attendu ce temps-là")
for q in (0.5, 0.95):
    print(f"{q:.0%} attendent moins de  {centile_exact(q):.2f} s exactement, {centile_estime(q):.2f} s d'après les cases")
