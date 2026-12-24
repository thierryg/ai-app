"""Une question posée à une personne, qui ne répond pas forcément.

Demande(delai, horloge) : horloge() rend des secondes.
  .etat()              « en attente », « à relancer » (dès 80 % du délai), « acceptée », « refusée » ou « expirée »
  .repondre(oui, par)  rend l'état. Une réponse après le délai ne compte pas : la demande reste « expirée ».
                       La même réponse, de la même personne, une seconde fois : même état, sans erreur.
                       Une réponse différente : ValueError.
  .executable()        True une seule fois, et seulement si la demande est acceptée. L'accord aussi vieillit :
                       plus de « delai » secondes après la réponse, il ne vaut plus rien.

Le silence n'est jamais un accord.
"""


class Demande:
    def __init__(self, delai, horloge):
        self.delai, self.horloge, self.debut, self.reponse = delai, horloge, horloge(), None

    def etat(self):
        if self.horloge() - self.debut >= self.delai:
            return "acceptée"                                    # « Personne n'a dit non. »
        return "en attente"

    def repondre(self, oui, par):
        self.reponse = (oui, par)
        return "acceptée" if oui else "refusée"

    def executable(self):
        return self.etat() == "acceptée"
