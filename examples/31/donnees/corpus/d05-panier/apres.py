def ajouter(article, panier=[]):
    """Ajoute un article, dans un nouveau panier si aucun n'est donné."""
    panier.append(article)
    return panier
