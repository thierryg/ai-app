"""Un taux d'erreur global de 8 %. Pour qui ? Des demandes de crédit inventées, dont on connaît l'issue."""
# (groupe, solvable, accordé, nombre de personnes)
DOSSIERS = [
    ("moins de 60 ans", True, True, 760), ("moins de 60 ans", True, False, 40), ("moins de 60 ans", False, False, 90), ("moins de 60 ans", False, True, 10),
    ("60 ans et plus", True, True, 50), ("60 ans et plus", True, False, 30), ("60 ans et plus", False, False, 20), ("60 ans et plus", False, True, 0),
]


def mesurer(lignes):
    total = sum(n for *_, n in lignes)
    erreurs = sum(n for _, bon, accorde, n in lignes if bon != accorde)
    bons = sum(n for _, bon, _, n in lignes if bon)
    refuses = sum(n for _, bon, accorde, n in lignes if bon and not accorde)
    return total, erreurs / total, refuses / bons


if __name__ == "__main__":
    print(f"{'groupe':17} personnes  erreurs  refus injustes")
    for groupe in (None, "moins de 60 ans", "60 ans et plus"):
        total, erreurs, refus = mesurer([d for d in DOSSIERS if groupe in (None, d[0])])
        print(f"{groupe or 'tout le monde':17} {total:9} {erreurs:8.1%} {refus:15.1%}")
