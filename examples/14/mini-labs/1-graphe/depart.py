"""Mini-lab 1 : dessinez d'abord le graphe sur papier. Trois nœuds, deux choix, une sortie de secours."""
from typing import TypedDict

from langgraph.graph import END, START, StateGraph

REPARATIONS = {"disque plein": "purger_disque", "arrêté": "redemarrer"}
ESSAIS = 3


class Etat(TypedDict):
    service: str
    cause: str
    essais: int
    issue: str


def construire(outils):
    """« outils » : un dictionnaire de fonctions, lire_journal, lire_etat, purger_disque et redemarrer."""
    # À FAIRE : trois fonctions. Chacune reçoit l'état, et ne rend que les champs qu'elle change.
    #   diagnostiquer : la cause vient du journal
    #   reparer       : l'outil dépend de la cause, et le compteur d'essais augmente
    #   verifier      : « resolu », « impossible » après ESSAIS essais, ou "" pour recommencer
    graphe = StateGraph(Etat)
    # À FAIRE : nœuds, arêtes, et deux arêtes conditionnelles. Une cause inconnue mène à END.
    return graphe.compile()


def lancer(outils, service):
    fin = construire(outils).invoke({"service": service, "cause": "", "essais": 0, "issue": ""})
    return fin["issue"] or "impossible"
