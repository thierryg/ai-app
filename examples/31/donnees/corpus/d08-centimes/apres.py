def en_centimes(montant):
    """Convertit des euros en centimes, au plus proche."""
    return int(montant * 100)


def total(lignes):
    centimes = [en_centimes(prix) * quantite for prix, quantite in lignes]
    return sum(centimes)
