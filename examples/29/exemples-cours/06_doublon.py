"""Le délai est dépassé. L'action a-t-elle eu lieu ? Relancer à l'aveugle, ou avec un numéro d'action."""
class Paiement:
    def __init__(self):
        self.verses, self.connus = 0, {}

    def verser(self, somme, numero=None):
        if numero in self.connus:
            return self.connus[numero]                             # Déjà fait : même réponse, sans rien refaire.
        self.verses += somme
        if numero:
            self.connus[numero] = "versé"
        if self.verses == somme:
            raise TimeoutError                                     # Le travail est fait, mais la réponse se perd.
        return "versé"


for numero in (None, "action-17"):
    p = Paiement()
    try:
        p.verser(100, numero)
    except TimeoutError:
        p.verser(100, numero)
    print(f"numéro : {numero or 'aucun':10} total versé : {p.verses}")
