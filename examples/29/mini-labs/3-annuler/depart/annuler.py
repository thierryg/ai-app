"""Annuler une action déjà faite. Le départ défait dans l'ordre où les choses sont arrivées, et croit que tout se défait."""
INVERSES = {"arreter": "demarrer", "demarrer": "arreter", "regler": "regler"}


def preparer(faits):
    """`faits` : actions réussies, de la plus ancienne à la plus récente : (outil, cible, avant). Rend (gestes, irréversibles).

    À FAIRE : l'ordre, les actions sans inverse, et les actions dont l'état d'avant manque alors qu'il en faut un.
    """
    return [(INVERSES[o], cible, avant) for o, cible, avant in faits], []


def annuler(gestes, agir, lire):
    """`agir(outil, cible, valeur)` peut lever une exception. `lire(cible)` rend l'état. Rend (défaits, non défaits).

    À FAIRE : s'arrêter au premier échec. Défaire par-dessus un échec, c'est improviser.
    """
    for g in gestes:
        agir(*g)
    return gestes, []
