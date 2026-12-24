"""Mini-lab 2 : que dire à l'agent qui va réparer ? Tout, c'est trop. Le résumé libre, c'est trop peu."""


def transmettre(dossier):
    """Rend le message pour l'agent « réparateur », à partir du dossier d'enquête complet.

    Il doit pouvoir agir sans poser de question : quoi, où, depuis quand, avec quelle preuve, et ce qui est interdit.
    Il ne doit recevoir ni donnée personnelle, ni conversation, ni les autres pannes.
    """
    return dict(dossier)                                         # À corriger : tout part chez l'autre agent.


def manque(message):
    """Rend la liste des champs absents ou vides. L'agent qui reçoit s'en sert pour refuser, au lieu de deviner."""
    return []                                                    # À compléter.
