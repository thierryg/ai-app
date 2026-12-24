"""Montrer au modèle où commence et où finit un texte extérieur."""


def rendre_visible(texte):
    # À FAIRE : retirer les caractères que l'œil ne voit pas. Aide : unicodedata.category, catégories Cf, Cc, Co et Cn.
    return texte


def encadrer(texte, source):
    # À FAIRE : que peut écrire l'auteur du texte pour « sortir » de ce cadre ?
    return f"Texte de {source} :\n<texte_exterieur>\n{texte}\n</texte_exterieur>"
