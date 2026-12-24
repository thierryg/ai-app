"""Fusionner deux classements : pourquoi pas les scores, pourquoi les rangs, et ce que change la constante k."""
PAR_SENS = {"P": 0.71, "Q": 0.69, "R": 0.68, "U": 0.55, "S": 0.40}
PAR_MOTS = {"S": 14.2, "R": 6.1, "T": 5.8}


def rrf(k, *listes):
    points = {}
    for liste in listes:
        for rang, document in enumerate(sorted(liste, key=liste.get, reverse=True), 1):
            points[document] = points.get(document, 0) + 1 / (k + rang)
    return sorted(points.items(), key=lambda p: -p[1])


def ecrire(titre, classement):
    print(f"{titre:<34}", "  ".join(f"{d} {s:.4f}" for d, s in classement))


somme = {d: PAR_SENS.get(d, 0) + PAR_MOTS.get(d, 0) for d in PAR_SENS | PAR_MOTS}
ecrire("somme des scores", sorted(somme.items(), key=lambda s: -s[1]))
ecrire("RRF, k = 60", rrf(60, PAR_SENS, PAR_MOTS))
ecrire("RRF, k = 1 (Qdrant par défaut)", rrf(1, PAR_SENS, PAR_MOTS))
print("\nce que vaut une première place, en nombre de dixièmes places :")
for k in (1, 10, 60):
    print(f"    k = {k:<3} {(k + 10) / (k + 1):.1f}")
