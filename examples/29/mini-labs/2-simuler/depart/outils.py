"""Un outil qui tombe en panne sur commande, et un appel qui y survit. Pour l'instant, ni l'un ni l'autre."""


class Lent(Exception):
    """Pas de réponse à temps. L'action a peut-être eu lieu, peut-être pas."""


class Defaillant:
    """Enveloppe un outil. `plan` : ce qui arrive à chaque appel, dans l'ordre. "ok", "avant" (perdu avant), "apres" (fait, réponse perdue), "vide"."""
    def __init__(self, outil, plan):
        self.outil, self.plan = outil, list(plan)

    def __call__(self, cible, numero):
        return self.outil(cible, numero)                           # À FAIRE : suivre le plan, puis « ok » quand il est fini.


def appeler(outil, cible, numero, lecture, essais=3):
    """À FAIRE : rend (état, réponse). « fait », « echec » ou « inconnu ». Une réponse vide n'est pas une réponse."""
    return "fait", outil(cible, numero)
