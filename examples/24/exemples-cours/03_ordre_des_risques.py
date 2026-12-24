"""Multiplier la gravité par la probabilité : pratique, et parfois dangereux."""
RISQUES = [                                                     # (risque, gravité de 1 à 4, probabilité de 1 à 4)
    ("réponse mal mise en page", 1, 4),
    ("mauvaise date de livraison", 2, 3),
    ("refus injuste d'un crédit", 4, 1),
    ("panne d'une heure", 2, 2),
    ("fuite de dossiers médicaux", 4, 1),
]


def par_produit(r):
    return -r[1] * r[2]


def par_gravite(r):                                             # D'abord ce qui ne se répare pas.
    return -r[1], -r[2]


if __name__ == "__main__":
    a, b = sorted(RISQUES, key=par_produit), sorted(RISQUES, key=par_gravite)
    print(f"{'gravité × probabilité':34} gravité d'abord")
    for x, y in zip(a, b):
        print(f"{x[1] * x[2]:2}  {x[0]:30} {y[1]}·{y[2]}  {y[0]}")
