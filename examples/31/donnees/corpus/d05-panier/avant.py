def ajouter(article, panier=None):
    """Ajoute un article, dans un nouveau panier si aucun n'est donné."""
    if panier is None:
        panier = []
    panier.append(article)
    return panier
