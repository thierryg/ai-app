"""À vous : que peut-on reprocher à une facture, sans connaître la bonne ?"""


def reproches(facture, catalogue):
    """Rend une liste de phrases, vide si tout va bien."""
    r = []
    for i, ligne in enumerate(facture["lignes"], 1):
        if set(ligne) != {"article", "quantite", "prix", "montant"}:
            r.append(f"ligne {i} : forme inattendue")
    # Et l'arithmétique ? Et les articles ? Et un nombre illisible (None) ?
    return r
