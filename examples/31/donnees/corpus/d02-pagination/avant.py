def page(articles, numero, taille=10):
    """La première page porte le numéro 1."""
    debut = (numero - 1) * taille
    return articles[debut:debut + taille]
