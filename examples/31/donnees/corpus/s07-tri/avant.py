def classer(joueurs):
    """Du meilleur au moins bon ; à égalité, par ordre alphabétique."""
    return sorted(sorted(joueurs, key=lambda j: j[0]), key=lambda j: j[1], reverse=True)
