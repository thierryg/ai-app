"""À compléter : transformer des morceaux d'octets en événements SSE."""


def evenements(morceaux):
    """Produit des couples (type, données). Un morceau réseau peut couper une ligne, ou même un caractère."""
    for morceau in morceaux:
        for ligne in morceau.decode().splitlines():
            if ligne.startswith("data: "):
                yield "message", ligne[6:]
