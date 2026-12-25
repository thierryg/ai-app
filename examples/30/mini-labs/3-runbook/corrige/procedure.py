"""« Si la file est bloquée, redémarrez-la. » Une phrase dans un wiki, devenue un programme.

Le monde offre : lire(mesure), agir(geste), attendre(). Chaque appel peut lever une erreur.
"""
ANORMAL, NORMAL, ESSAIS = 100, 50, 3


def derouler(monde, accord):
    """Rend (issue, journal). Issue : inutile, refusé, réparé, échec."""
    journal = []

    def noter(quoi):
        journal.append(quoi)

    try:
        attente = monde.lire("attente")
        noter(f"avant : {attente}")
        if attente < ANORMAL:                                      # L'alerte est ancienne. La file s'est peut-être vidée seule.
            return "inutile", journal
        if not accord("redémarrer la file", attente):
            noter("refusé")
            return "refusé", journal
        noter("geste : redémarrer la file")                        # Écrit AVANT d'agir : si tout s'arrête ici, on saura.
        monde.agir("redémarrer")
        for _ in range(ESSAIS):
            monde.attendre()
            attente = monde.lire("attente")
            noter(f"après : {attente}")
            if attente < NORMAL:                                   # Le geste « a réussi » quand la file se vide, pas quand la commande rend 0.
                return "réparé", journal
    except OSError as e:
        noter(f"erreur : {e}")
    noter("appeler l'astreinte")                                   # Jamais un deuxième redémarrage.
    return "échec", journal
