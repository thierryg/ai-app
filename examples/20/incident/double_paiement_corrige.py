"""La correction : la clé naît dans le workflow, avant le premier essai.

Une seconde du récit dure ici un centième de seconde.
"""
import concurrent.futures
import time

SECONDE = 0.01
RELEVE, JOURNAL = [], []


class Banque:
    def __init__(self):
        self.cles = {}

    def payer(self, montant, cle, lenteur):
        """La banque respecte la clé d'idempotence : même clé, même débit."""
        if cle not in self.cles:
            self.cles[cle] = f"débit de {montant} €"
            time.sleep(lenteur * SECONDE)
            RELEVE.append(self.cles[cle])
        return self.cles[cle]


def activite_payer(banque, montant, cle, lenteur):
    return banque.payer(montant, cle, lenteur)


def executer(activite, *arguments, delai, essais=3):
    """Ce que fait le moteur : attendre un peu, puis considérer l'essai comme perdu."""
    with concurrent.futures.ThreadPoolExecutor() as fils:
        for numero in range(1, essais + 1):
            try:
                resultat = fils.submit(activite, *arguments, 8 if numero == 1 else 1).result(timeout=delai * SECONDE)
                JOURNAL.append(f"essai {numero} : {resultat}")
                return resultat
            except concurrent.futures.TimeoutError:
                JOURNAL.append(f"essai {numero} : délai de {delai} s dépassé")


if __name__ == "__main__":
    executer(activite_payer, Banque(), 276, "v-1-paiement", delai=5)   # Même délai trop court : la clé suffit déjà.
    print("journal du workflow :", *JOURNAL, sep="\n   ")
    print("relevé du voyageur :", *RELEVE, sep="\n   ")
