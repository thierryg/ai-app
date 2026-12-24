"""Deux calculs à faire avant d'ajouter un agent : ce que devient la qualité, et ce que devient la durée."""


def chaine(p, n):
    """n agents à la suite, chacun juste avec la probabilité p : une seule erreur suffit à gâcher la fin."""
    return p ** n


def chaine_controlee(p, n, detection):
    """Un contrôle après chaque maillon attrape une part des erreurs, et fait recommencer une fois."""
    return (p + (1 - p) * detection * p) ** n


def duree(travaux, places, commun):
    """« commun » : ce qui ne se partage pas, la répartition et la synthèse. Le reste se range sur les places libres."""
    files = [0.0] * places
    for t in sorted(travaux, reverse=True):
        files[files.index(min(files))] += t
    return commun + max(files)


print("agents à la suite | chacun juste à 95 % | avec un contrôle qui voit 80 % des erreurs")
for n in (1, 3, 5, 10):
    print(f"{n:>17} | {chaine(0.95, n):>19.0%} | {chaine_controlee(0.95, n, 0.8):.0%}")

travaux = [4, 4, 4, 4, 4, 12]                                    # Six journaux, dont un très long.
print("\nplaces | durée | gain")
for places in (1, 2, 3, 6, 12):
    d = duree(travaux, places, commun=3)
    print(f"{places:>6} | {d:>4.0f} s | ×{duree(travaux, 1, 3) / d:.1f}")
