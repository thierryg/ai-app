"""Mini-lab 1 : le coût d'une conversation. Prix en dollars par million de jetons, donc en microdollars par jeton."""

TARIF = {"entree": 2.0, "ecriture": 2.5, "cache": 0.10, "sortie": 10.0}


def cout_tour(tarif, deja_vu, nouveau, sortie, cache):
    """« deja_vu » : jetons déjà envoyés au tour précédent. « nouveau » : le reste de l'entrée.

    Avec un cache, le déjà vu est lu au prix « cache », et le nouveau est écrit au prix « ecriture ».
    """
    return sortie * tarif["sortie"]             # À compléter.


def conversation(tarif, tours, systeme, question, reponse, cache=False):
    """Le coût de chaque tour. Tout l'historique repart à chaque appel."""
    couts, deja_vu, nouveau = [], 0, systeme + question
    for _ in range(tours):
        couts.append(cout_tour(tarif, deja_vu, nouveau, reponse, cache))
        # À compléter : que contient l'entrée du tour suivant ?
    return couts
