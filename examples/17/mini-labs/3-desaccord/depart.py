"""Mini-lab 3 : deux agents ont lu le même journal, et ne sont pas d'accord. Qui croire ?"""


def verifier(avis, journal):
    """Vrai si la preuve citée est une ligne du journal. Sans panne, il n'y a rien à prouver."""
    return True                                                  # À corriger.


def trancher(a, b, journal, arbitre):
    """Rend (avis retenu ou None, comment), où comment vaut « accord », « preuve », « arbitre » ou « humain ».

    « arbitre(a, b, journal) » coûte un appel au modèle. Ne l'appelez que s'il le faut, et contrôlez aussi sa réponse.
    """
    return arbitre(a, b, journal), "arbitre"                     # À corriger : l'arbitre décide de tout, même quand il n'y a rien à décider.
