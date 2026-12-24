"""Mini-lab 2 : un budget pour toute la mission, contrôlé AVANT chaque dépense."""


class Epuise(Exception):
    pass


class Budget:
    def __init__(self, tours, jetons):
        self.tours, self.jetons = tours, jetons

    def reserver(self, jetons_lus, sortie_max):
        """Autorise un appel, ou lève Epuise. Rend la longueur de réponse permise."""
        if self.tours < 1:
            raise Epuise("plus de tours")
        permis = min(sortie_max, self.jetons - jetons_lus)      # Le contexte se paie aussi : il est relu à chaque tour.
        if permis < 50:                                         # Trop court pour répondre : mieux vaut ne pas appeler.
            raise Epuise("plus assez de jetons")
        self.tours -= 1
        return permis

    def payer(self, jetons_lus, jetons_ecrits):
        self.jetons -= jetons_lus + jetons_ecrits
