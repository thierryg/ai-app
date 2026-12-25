"""Un seuil fixe, réglé pour le jour. La même panne, à 3 h puis à 11 h."""
import math


def connexions(heure):
    """Une journée ordinaire : 40 la nuit, 200 à 14 h."""
    return 120 - 80 * math.cos((heure - 2) / 24 * 2 * math.pi)


for seuil in (120, 150, 230):
    fausses = sum(connexions(h) > seuil for h in range(24))
    nuit, jour = connexions(3) * 3, connexions(11) * 3             # La panne : trois fois plus de connexions que d'habitude.
    print(f"seuil {seuil} : {fausses:2} heures de fausse alerte par jour   panne à 3 h ({nuit:.0f}) : {'vue' if nuit > seuil else 'MANQUÉE'}   panne à 11 h ({jour:.0f}) : {'vue' if jour > seuil else 'MANQUÉE'}")
