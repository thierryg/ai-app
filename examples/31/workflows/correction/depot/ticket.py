from duree import en_minutes, en_texte
from tarif import prix


def ticket(entree, sortie, abonne=False):
    """Le texte imprimé à la borne. Les heures sont données ainsi : « 14h30 »."""
    minutes = en_minutes(sortie) - en_minutes(entree)
    return f"Durée {en_texte(minutes)}, à payer {prix(minutes, abonne):.2f} €"
