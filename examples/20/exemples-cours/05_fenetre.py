"""Mourir entre « agir » et « noter ». Aucun moteur ne supprime cet instant. La clé, elle, le rend inoffensif."""
import tempfile

from moteur import Moteur


class Mort(BaseException):
    pass


class Banque:
    def __init__(self):
        self.debits = {}

    def payer(self, montant, cle):
        cle = cle or f"envoi-{len(self.debits)}"     # Sans clé, chaque envoi est un nouveau paiement.
        self.debits.setdefault(cle, montant)
        return cle


def essai(cle, instant):
    banque, vie = Banque(), {"n": 1}

    def activite():
        if vie["n"] == 1 and instant == "avant d'agir":
            raise Mort
        banque.payer(276, cle)
        if vie["n"] == 1 and instant == "entre agir et noter":
            raise Mort
        return "payé"

    with tempfile.TemporaryDirectory() as dossier:
        moteur = Moteur(f"{dossier}/j.sqlite")
        workflow = lambda ctx: ctx.etape("payer", activite)
        try:
            moteur.lancer("v-1", workflow)
            if instant == "après avoir noté":
                raise Mort
        except Mort:
            vie["n"] = 2
            moteur.lancer("v-1", workflow)
    return len(banque.debits)


if __name__ == "__main__":
    print(f"{'mort…':22} sans clé   avec la clé « v-1-paiement »")
    for instant in ("avant d'agir", "entre agir et noter", "après avoir noté"):
        print(f"{instant:22} {essai(None, instant)} débit    {essai('v-1-paiement', instant)} débit")
