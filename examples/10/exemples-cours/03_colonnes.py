"""Un PDF ne contient pas de texte : il contient des mots posés à des coordonnées. À nous de trouver l'ordre."""

# (gauche, haut, mot), comme les fournit un extracteur. Deux colonnes, trois lignes.
MOTS = [(10, 10, "Les travaux"), (60, 10, "Le Wi-Fi est"),
        (10, 20, "commencent"), (60, 20, "coupé pendant"),
        (10, 30, "lundi."), (60, 30, "le samedi.")]


def ordre_naif(mots):
    return " ".join(mot for _, _, mot in sorted(mots, key=lambda m: (m[1], m[0])))


def gouttiere(mots, largeur_min=25):
    """Cherche le plus grand vide horizontal entre deux débuts de mots."""
    gauches = sorted({m[0] for m in mots})
    ecart, coupe = max(((b - a, (a + b) / 2) for a, b in zip(gauches, gauches[1:])), default=(0, 0))
    return coupe if ecart >= largeur_min else None


def ordre_colonnes(mots):
    coupe = gouttiere(mots)
    if coupe is None:
        return ordre_naif(mots)
    return ordre_naif([m for m in mots if m[0] < coupe]) + " " + ordre_naif([m for m in mots if m[0] >= coupe])


if __name__ == "__main__":
    print("ligne par ligne :", ordre_naif(MOTS))
    print("par colonne     :", ordre_colonnes(MOTS))
