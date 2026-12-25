"""À vous : quatre réglages à revoir."""
import voix

TAILLE = "tiny"
LANGUE = "en"
INDICE = None
SILENCE_MAX = 1.0


def comprendre(son):
    """Rend le texte, ou None si personne n'a parlé."""
    texte, silence, _ = voix.transcrire(son, TAILLE, LANGUE, INDICE)
    return texte if silence <= SILENCE_MAX else None
