def resume(texte, longueur=20):
    """Coupe le texte. La marque de coupure compte dans la longueur."""
    if len(texte) <= longueur:
        return texte
    return texte[:longueur - 1] + "…"
