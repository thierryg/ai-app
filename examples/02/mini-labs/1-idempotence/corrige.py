"""Même clé, même demande : même réponse, et un seul débit."""
import threading


class CleReutilisee(Exception):
    """La même clé accompagne une demande différente : c'est une erreur du client."""


class Paiements:
    def __init__(self):
        self.debits, self.reponses, self.verrou = [], {}, threading.Lock()

    def payer(self, cle, montant):
        with self.verrou:  # Vérifier et enregistrer forment une seule opération.
            if cle in self.reponses:
                ancien_montant, reponse = self.reponses[cle]
                if ancien_montant != montant:
                    raise CleReutilisee(cle)
                return reponse
            self.debits.append(montant)
            reponse = {"numero": len(self.debits), "montant": montant}
            self.reponses[cle] = montant, reponse
            return reponse
