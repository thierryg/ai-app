"""Un graphe sans boucle, ou une machine à états ? Le même dossier, deux façons de le décrire."""
from graphlib import CycleError, TopologicalSorter

DAG = {"résumer": {"extraire"}, "traduire": {"extraire"}, "publier": {"résumer", "traduire"}}
TRANSITIONS = {
    ("brouillon", "soumettre"): "à valider",
    ("à valider", "accepter"): "réservé",
    ("à valider", "corriger"): "brouillon",
    ("à valider", "expirer"): "expiré",
}


def ordre(dag):
    tri = TopologicalSorter(dag)
    tri.prepare()
    vagues = []
    while tri.is_active():
        prets = sorted(tri.get_ready())
        vagues.append(prets)
        tri.done(*prets)
    return vagues


def avancer(etat, evenement):
    if (etat, evenement) not in TRANSITIONS:
        raise ValueError(f"« {evenement} » est interdit dans l'état « {etat} »")
    return TRANSITIONS[etat, evenement]


if __name__ == "__main__":
    print("DAG, par vagues :", ordre(DAG))
    try:
        ordre({**DAG, "extraire": {"publier"}})
    except CycleError:
        print("DAG avec un retour en arrière : impossible, c'est un cycle")
    etat = "brouillon"
    for evenement in ("soumettre", "corriger", "soumettre", "accepter", "corriger"):
        try:
            suivant = avancer(etat, evenement)
            print(f"{etat} --{evenement}--> {suivant}")
            etat = suivant
        except ValueError as erreur:
            print("refusé :", erreur)
