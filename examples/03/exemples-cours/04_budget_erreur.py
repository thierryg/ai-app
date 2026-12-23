"""Budget d'erreur : combien de pannes peut-on encore se permettre, et à quelle vitesse le consomme-t-on ?"""

OBJECTIF = 0.995          # SLO : 99,5 % des demandes réussissent, sur 30 jours.
JOURS = 30


def budget(demandes_prevues):
    return round(demandes_prevues * (1 - OBJECTIF))


def vitesse(echecs, demandes):
    """1 : le budget dure exactement 30 jours. 10 : il sera vide en 3 jours."""
    return (echecs / demandes) / (1 - OBJECTIF)


if __name__ == "__main__":
    print("budget pour 600 000 demandes en 30 jours :", budget(600_000), "échecs")
    for titre, echecs, demandes in (("journée calme", 60, 20_000), ("nouvelle version", 1_000, 20_000)):
        v = vitesse(echecs, demandes)
        print(f"{titre:<17}{echecs / demandes:.1%} d'échecs, vitesse {v:.1f}, budget vide en {JOURS / v:.0f} jours")
    minutes = JOURS * 24 * 60 * (1 - OBJECTIF)
    print(f"même objectif lu en temps : {minutes:.0f} minutes d'arrêt sur 30 jours")
