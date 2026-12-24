"""Lot ou flux : combien de temps un document déposé reste-t-il invisible, et combien de travail refait-on ?"""
import random


def simuler(depots, intervalle, par_document, fixe):
    """Un traitement démarre toutes les « intervalle » secondes et prend ce qui est arrivé. Tout est en secondes."""
    attentes, occupation, libre = [], 0, 0
    restants = sorted(depots)
    depart = intervalle
    while restants:
        debut = max(depart, libre)
        pris = [t for t in restants if t <= debut]
        restants = restants[len(pris):]
        if pris:
            libre = debut + fixe + par_document * len(pris)
            occupation += libre - debut
            attentes += [libre - t for t in pris]
        depart += intervalle
    return sum(attentes) / len(attentes), max(attentes), occupation


if __name__ == "__main__":
    hasard = random.Random(1)
    journee = [hasard.uniform(8 * 3600, 18 * 3600) for _ in range(200)]
    print("200 documents déposés entre 8 h et 18 h, 2 s par document, 30 s de démarrage")
    print("rythme            attente moyenne   attente maximale   calcul")
    for nom, intervalle in (("chaque nuit", 86400), ("chaque heure", 3600), ("chaque minute", 60)):
        moyenne, pire, calcul = simuler(journee, intervalle, 2, 30)
        print(f"{nom:<18}{moyenne / 60:>9.1f} min {pire / 60:>14.1f} min {calcul / 60:>9.1f} min")
    # Un consommateur toujours démarré n'a plus de coût fixe : il prend chaque document dès son arrivée.
    moyenne, pire, calcul = simuler(journee, 1, 2, 0)
    print(f"{'au fil de l’eau':<18}{moyenne:>9.1f} s   {pire:>14.1f} s   {calcul / 60:>9.1f} min")
