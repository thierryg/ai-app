import threading


class Demande:
    def __init__(self, delai, horloge):
        self.delai, self.horloge, self.debut = delai, horloge, horloge()
        self.reponse, self.repondue, self.prise, self.verrou = None, None, False, threading.Lock()

    def etat(self):
        if self.reponse:
            return "acceptée" if self.reponse[0] else "refusée"
        age = self.horloge() - self.debut
        return "expirée" if age >= self.delai else "à relancer" if age >= 0.8 * self.delai else "en attente"

    def repondre(self, oui, par):
        with self.verrou:
            if self.reponse and self.reponse != (oui, par):
                raise ValueError(f"déjà {self.etat()} par {self.reponse[1]}")
            if not self.reponse and self.etat() != "expirée":
                self.reponse, self.repondue = (oui, par), self.horloge()
            return self.etat()

    def executable(self):
        with self.verrou:                                        # Regarder et prendre, d'un seul geste.
            if self.prise or self.etat() != "acceptée" or self.horloge() - self.repondue > self.delai:
                return False
            self.prise = True
            return True
