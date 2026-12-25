"""Demander à l'agent de s'arrêter, ou lui retirer les mains ? L'un dépend de lui, l'autre non."""
class Outils:
    def __init__(self):
        self.permis, self.faits = True, 0

    def agir(self):
        if not self.permis:
            raise PermissionError
        self.faits += 1


def agent(outils, message, obeit):
    for tour in range(10):
        if tour >= 3 and message and obeit:
            return
        try:
            outils.agir()
        except PermissionError:
            return
        if tour == 2 and not message:
            outils.permis = False                                  # Le superviseur coupe, sans prévenir.


for nom, message, obeit in (("on le lui demande, il obéit", True, True), ("on le lui demande, il continue", True, False), ("on coupe ses droits", False, False)):
    o = Outils()
    agent(o, message, obeit)
    print(f"{nom:32} actions faites : {o.faits}")
