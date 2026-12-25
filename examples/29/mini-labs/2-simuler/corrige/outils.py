"""Un outil qui tombe en panne sur commande, et un appel qui y survit."""


class Lent(Exception):
    """Pas de réponse à temps. L'action a peut-être eu lieu, peut-être pas."""


class Defaillant:
    """Enveloppe un outil. `plan` : ce qui arrive à chaque appel, dans l'ordre. "ok", "avant" (perdu avant), "apres" (fait, réponse perdue), "vide"."""
    def __init__(self, outil, plan):
        self.outil, self.plan = outil, list(plan)

    def __call__(self, cible, numero):
        cas = self.plan.pop(0) if self.plan else "ok"
        if cas == "avant":
            raise Lent
        reponse = self.outil(cible, numero)
        if cas == "apres":
            raise Lent
        return "" if cas == "vide" else reponse


def appeler(outil, cible, numero, lecture, essais=3):
    """Rend (état, réponse). « fait », « echec » ou « inconnu ». Le même numéro à chaque essai : l'outil reconnaît un doublon."""
    for _ in range(essais):
        try:
            if reponse := outil(cible, numero):
                return "fait", reponse
        except Lent:
            pass
    return ("echec" if lecture else "inconnu"), None               # Une lecture perdue n'a rien changé. Une action perdue, on ne sait pas.
