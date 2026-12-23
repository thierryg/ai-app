"""Mini-lab 1 : le coût d'une conversation. Prix en dollars par million de jetons, donc en microdollars par jeton."""

TARIF = {"entree": 2.0, "ecriture": 2.5, "cache": 0.10, "sortie": 10.0}


def cout_tour(tarif, deja_vu, nouveau, sortie, cache):
    """« deja_vu » : jetons déjà envoyés au tour précédent. « nouveau » : le reste de l'entrée."""
    if not cache:
        return (deja_vu + nouveau) * tarif["entree"] + sortie * tarif["sortie"]
    return deja_vu * tarif["cache"] + nouveau * tarif["ecriture"] + sortie * tarif["sortie"]


def conversation(tarif, tours, systeme, question, reponse, cache=False):
    """Le coût de chaque tour. Tout l'historique repart à chaque appel."""
    couts, deja_vu, nouveau = [], 0, systeme + question
    for _ in range(tours):
        couts.append(cout_tour(tarif, deja_vu, nouveau, reponse, cache))
        deja_vu, nouveau = deja_vu + nouveau, reponse + question
    return couts


if __name__ == "__main__":
    print("tours   sans cache   avec cache   (millièmes de dollar)")
    for tours in (1, 5, 20, 50):
        sans, avec = (sum(conversation(TARIF, tours, 2000, 50, 200, cache)) / 1000 for cache in (False, True))
        print(f"{tours:5}   {sans:10.1f}   {avec:10.1f}")
