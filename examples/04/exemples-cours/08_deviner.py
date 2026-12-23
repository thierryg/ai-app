"""Pourquoi un modèle invente : le barème récompense celui qui devine."""


def esperance(confiance, penalite):
    """Note moyenne de celui qui répond, si une erreur coûte « penalite » point."""
    return confiance * 1 - (1 - confiance) * penalite


if __name__ == "__main__":
    print("confiance   juste/faux   erreur : -1   erreur : -3    s'abstenir")
    for confiance in (0.1, 0.4, 0.6, 0.9):
        notes = [esperance(confiance, p) for p in (0, 1, 3)]
        print(f"{confiance:>9.0%}" + "".join(f"{n:>13.1f}{'*' if n > 0 else ' '}" for n in notes) + f"{0:>12.1f}")
    print("* répondre rapporte plus que se taire")
