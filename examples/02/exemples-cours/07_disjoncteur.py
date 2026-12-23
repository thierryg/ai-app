"""Un disjoncteur suivi seconde par seconde. Le temps est simulé : le résultat est toujours le même."""


class Disjoncteur:
    def __init__(self, seuil, repos):
        self.seuil, self.repos, self.echecs, self.ouvert_depuis = seuil, repos, 0, None

    def etat(self, instant):
        if self.ouvert_depuis is None:
            return "fermé"
        return "ouvert" if instant - self.ouvert_depuis < self.repos else "à l'essai"

    def signaler(self, succes, instant):
        if succes:
            self.echecs, self.ouvert_depuis = 0, None
        else:
            self.echecs += 1
            if self.echecs >= self.seuil:
                self.ouvert_depuis = instant


if __name__ == "__main__":
    disjoncteur, appels = Disjoncteur(seuil=3, repos=4), 0
    print("temps  serveur  état        action")
    for instant in range(16):
        en_panne = 2 <= instant < 10
        etat = disjoncteur.etat(instant)
        if etat == "ouvert":
            action = "refus immédiat"
        else:
            appels += 1
            disjoncteur.signaler(not en_panne, instant)
            action = "appel : échec" if en_panne else "appel : succès"
        print(f"{instant:>3} s  {'panne' if en_panne else 'sain':<7}  {etat:<10}  {action}")
    print(f"{appels} appels émis sur 16 demandes")
