"""« Si la file est bloquée, redémarrez-la. » Une phrase dans un wiki, devenue un programme.

Le monde offre : lire(mesure), agir(geste), attendre(). Chaque appel peut lever une erreur.
"""
ANORMAL, NORMAL, ESSAIS = 100, 50, 3


def derouler(monde, accord):
    """Rend (issue, journal). Issue : inutile, refusé, réparé, échec."""
    journal = []
    monde.agir("redémarrer")                                       # À FAIRE : que manque-t-il avant ? et après ?
    return "réparé", journal
