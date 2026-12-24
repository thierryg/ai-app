"""« Au moins une fois » : le courtier redonne un message dont il n'a pas reçu l'accusé. Qui écrit deux fois ?"""


class Courtier:
    """Le strict nécessaire : un message reste en attente tant qu'il n'est pas acquitté."""

    def __init__(self, messages):
        self.en_attente = list(messages)

    def recevoir(self):
        return self.en_attente[0] if self.en_attente else None

    def acquitter(self, message):
        self.en_attente.remove(message)


class Panne(Exception):
    pass


def ajouter(base, message):
    base.append(message["texte"])


def remplacer(base, message):
    if message["cle"] not in [cle for cle, _ in base]:
        base.append((message["cle"], message["texte"]))


def consommer(courtier, base, ecrire, tomber_apres=None, acquitter_avant=False):
    while message := courtier.recevoir():
        if acquitter_avant:
            courtier.acquitter(message)
        if tomber_apres == (message["cle"], "accusé"):
            raise Panne
        ecrire(base, message)
        if tomber_apres == (message["cle"], "écriture"):
            raise Panne
        if not acquitter_avant:
            courtier.acquitter(message)


def scenario(ecrire, tomber_apres, acquitter_avant=False):
    courtier, base = Courtier([{"cle": c, "texte": f"fragment {c}"} for c in "ABC"]), []
    try:
        consommer(courtier, base, ecrire, tomber_apres, acquitter_avant)
    except Panne:
        consommer(courtier, base, ecrire, None, acquitter_avant)  # Le programme redémarre.
    return len(base)


if __name__ == "__main__":
    print("3 messages, arrêt brutal pendant le deuxième")
    print("acquitter avant d'écrire             :", scenario(ajouter, ("B", "accusé"), True), "fragments, un perdu")
    print("écrire puis acquitter, simple ajout  :", scenario(ajouter, ("B", "écriture")), "fragments, un en double")
    print("écrire puis acquitter, clé unique    :", scenario(remplacer, ("B", "écriture")), "fragments")
