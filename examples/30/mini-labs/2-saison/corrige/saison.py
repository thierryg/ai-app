"""« Normal » dépend de l'heure et du jour. Une mesure est un couple (t en secondes, valeur). t = 0 est un lundi à 0 h."""
import statistics

HEURE, SEMAINE = 3600, 7 * 86400


def case(t):
    """L'heure de la semaine, de 0 (lundi, 0 h) à 167 (dimanche, 23 h)."""
    return t % SEMAINE // HEURE


def repere(passe, t):
    """(centre, écart habituel) pour l'instant t, d'après les semaines précédentes. None si l'on a moins de trois points."""
    semaine = t // SEMAINE
    memes = [v for quand, v in passe if case(quand) == case(t) and quand // SEMAINE < semaine]
    if len(memes) < 3:
        return None
    centre = statistics.median(memes)
    habituel = 1.4826 * statistics.median([abs(v - centre) for v in memes])
    return centre, max(habituel, 0.05 * abs(centre), 0.001)        # Une série trop sage rendrait tout suspect.


def ecart(passe, t, valeur):
    """De combien d'écarts habituels s'éloigne-t-on ? Négatif : trop bas. None : on ne sait pas."""
    r = repere(passe, t)
    return None if r is None else (valeur - r[0]) / r[1]


def anormale(passe, t, valeur, seuil=6):
    e = ecart(passe, t, valeur)
    return e is not None and abs(e) >= seuil
