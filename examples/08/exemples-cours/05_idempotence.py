"""La réponse se perd, le programme réessaie : combien de tickets sont créés ?"""


class Tickets:
    def __init__(self):
        self.liste, self.par_cle = [], {}

    def creer(self, titre, cle=None):
        if cle in self.par_cle:                    # Déjà fait : on rend le même résultat, sans recommencer.
            return self.par_cle[cle]
        self.liste.append(titre)
        numero = len(self.liste)
        if cle:
            self.par_cle[cle] = numero
        return numero


def appeler_avec_reprise(outil, **arguments):
    outil(**arguments)                             # Premier essai : l'action a lieu, puis la réponse se perd.
    return outil(**arguments)                      # Le programme n'a rien reçu. Il recommence.


for nom, cle in (("sans clé", None), ("avec clé", "conversation-7/appel-a1")):
    tickets = Tickets()
    numero = appeler_avec_reprise(tickets.creer, titre="Disque plein", cle=cle)
    print(f"{nom} : ticket n° {numero} annoncé, {len(tickets.liste)} créé(s)")
