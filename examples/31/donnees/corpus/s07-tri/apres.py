def classer(joueurs):
    """Du meilleur au moins bon ; à égalité, par ordre alphabétique."""
    return sorted(joueurs, key=lambda j: (-j[1], j[0]))
