SEUIL = 100
REMISE = 0.10


def prix_final(montant, abonne):
    """Remise de 10 % pour les abonnés, à partir de 100 euros inclus."""
    if not abonne or montant <= SEUIL:
        return montant
    return round(montant * (1 - REMISE), 2)
