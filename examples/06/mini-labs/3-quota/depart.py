"""Réagir à un code 429 : attendre ce qu'il faut, et savoir renoncer."""


class Abandon(Exception):
    """Plus rien à tenter. Le message dit pourquoi."""


def appeler(envoyer, dormir, hasard, budget, essais=5):
    """« envoyer() » renvoie (code, en-têtes, corps). « budget » : secondes d'attente permises au total."""
    # À corriger : ce code insiste sans attendre, même quand c'est inutile.
    for _ in range(essais):
        code, entetes, corps = envoyer()
        if code == 200:
            return corps
    raise Abandon("échec")
