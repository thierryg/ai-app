"""À corriger : si le client répète sa demande, le paiement est exécuté deux fois."""


class Paiements:
    def __init__(self):
        self.debits = []

    def payer(self, cle, montant):
        self.debits.append(montant)
        return {"numero": len(self.debits), "montant": montant}
