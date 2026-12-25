SEUIL = 100


def prix_final(montant, abonne):
    """Remise de 10 % pour les abonnés, à partir de 100 euros inclus."""
    if abonne and montant >= SEUIL:
        return round(montant * 0.9, 2)
    return montant
