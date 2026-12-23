"""Mini-lab 3 : un budget avec alertes et réservation."""


class Depassement(Exception):
    pass


class Budget:
    def __init__(self, plafond, alertes=(0.5, 0.8)):
        self.plafond, self.depense, self.reserve, self.a_venir = plafond, 0, 0, sorted(alertes)

    def reserver(self, pire):
        """Avant l'appel : bloque le montant maximal, ou refuse."""
        # À compléter : que faut-il comparer au plafond ?
        self.reserve += pire
        return pire

    def regler(self, reserve, reel):
        """Après l'appel : rend la réservation, ajoute le prix réel. Renvoie les alertes franchies, une seule fois chacune."""
        self.reserve -= reserve
        self.depense += reel
        return []                               # À compléter : chaque alerte part une seule fois.


def observer(plafond, simultanees, pire, reel, avec_reserve):
    """Lance des vagues de requêtes simultanées jusqu'au premier refus. Renvoie la dépense finale."""
    budget = Budget(plafond)
    for _ in range(1000):
        admises = []
        for _ in range(simultanees):
            try:
                admises.append(budget.reserver(pire if avec_reserve else 0))
                if not avec_reserve and budget.depense >= plafond:
                    admises.pop()
                    raise Depassement
            except Depassement:
                break
        if not admises:
            return budget.depense
        for reserve in admises:
            budget.regler(reserve, reel)
    return budget.depense


if __name__ == "__main__":
    print("budget 1 000, requête à 30, réservation au pire de 100")
    for simultanees in (1, 10, 50):
        print(f"{simultanees:3} à la fois   sans réservation {observer(1000, simultanees, 100, 30, False):5}"
              f"   avec réservation {observer(1000, simultanees, 100, 30, True):5}")
