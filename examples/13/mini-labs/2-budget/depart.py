"""Mini-lab 2 : un budget pour toute la mission, contrôlé AVANT chaque dépense."""


class Epuise(Exception):
    pass


class Budget:
    def __init__(self, tours, jetons):
        self.tours, self.jetons = tours, jetons

    def reserver(self, jetons_lus, sortie_max):
        """Autorise un appel, ou lève Epuise. Rend la longueur de réponse permise.

        À écrire : refuser s'il n'y a plus de tour, réduire la réponse à ce qui reste, refuser s'il reste moins de 50 jetons.
        """
        return sortie_max

    def payer(self, jetons_lus, jetons_ecrits):
        pass                                                    # À écrire.
