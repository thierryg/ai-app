"""« Normal » dépend de l'heure et du jour. Une mesure est un couple (t en secondes, valeur). t = 0 est un lundi à 0 h."""
import statistics

HEURE, SEMAINE = 3600, 7 * 86400


def case(t):
    """L'heure de la semaine, de 0 (lundi, 0 h) à 167 (dimanche, 23 h)."""
    return 0                                                       # À FAIRE


def repere(passe, t):
    """(centre, écart habituel) pour l'instant t, d'après les semaines précédentes. None si l'on a moins de trois points."""
    valeurs = [v for _, v in passe]                                # À FAIRE : seulement la même case, seulement les semaines d'avant.
    return statistics.fmean(valeurs), statistics.pstdev(valeurs)   # À FAIRE : une journée folle ne doit pas tout fausser.


def ecart(passe, t, valeur):
    """De combien d'écarts habituels s'éloigne-t-on ? Négatif : trop bas. None : on ne sait pas."""
    centre, habituel = repere(passe, t)
    return (valeur - centre) / habituel


def anormale(passe, t, valeur, seuil=6):
    return ecart(passe, t, valeur) >= seuil                        # À FAIRE
