def page(articles, numero, taille=10):
    """La première page porte le numéro 1."""
    debut = numero * taille
    fin = debut + taille
    return articles[debut:fin]
