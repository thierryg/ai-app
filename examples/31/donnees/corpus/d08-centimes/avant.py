def en_centimes(montant):
    """Convertit des euros en centimes, au plus proche."""
    return round(montant * 100)


def total(lignes):
    return sum(en_centimes(prix) * quantite for prix, quantite in lignes)
