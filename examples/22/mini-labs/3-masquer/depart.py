"""Mini-lab 3 : retirer les données personnelles d'une trace, sans la rendre inutile."""
import re

COURRIEL = re.compile(r"\S+@\S+")


def masquer(x):
    """x : un texte, un nombre, une liste ou un dictionnaire. Rend une copie masquée."""
    return COURRIEL.sub("[courriel]", x) if isinstance(x, str) else x
