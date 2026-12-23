"""Que perd-on si un acteur disparaît ? Un parcours du graphe des dépendances."""

# Architecture fictive : chaque élément dépend de tous ceux de sa liste. « a|b » : l'un ou l'autre suffit.
DEPENDANCES = {
    "assistant support": ["framework", "modèle principal|modèle de secours", "base vectorielle"],
    "résumé de réunions": ["agent vocal"],
    "agent vocal": ["modèle principal"],
    "revue de code": ["agent de code"],
    "agent de code": ["modèle principal"],
}
SERVICES = ("assistant support", "résumé de réunions", "revue de code")


def disponible(element, disparu):
    if element == disparu:
        return False
    return all(any(disponible(choix, disparu) for choix in besoin.split("|"))
               for besoin in DEPENDANCES.get(element, []))


def services_perdus(disparu):
    return [s for s in SERVICES if not disponible(s, disparu)]


if __name__ == "__main__":
    for element in ("modèle principal", "modèle de secours", "agent vocal", "framework"):
        print(f"sans {element:<18}: {', '.join(services_perdus(element)) or 'aucun service perdu'}")
