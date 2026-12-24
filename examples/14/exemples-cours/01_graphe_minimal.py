"""LangGraph sans modèle : des nœuds, des arêtes, un état. Chaque ligne affichée est un nœud exécuté."""
from typing import TypedDict

from langgraph.graph import END, START, StateGraph


class Etat(TypedDict):
    essais: int
    marche: bool


def redemarrer(etat):
    return {"essais": etat["essais"] + 1}


def relire(etat):
    return {"marche": etat["essais"] >= 2}                       # Le service ne repart qu'au deuxième essai.


def apres_lecture(etat):
    if etat["marche"]:
        return END
    return "redemarrer" if etat["essais"] < 3 else END


graphe = StateGraph(Etat)
graphe.add_node(redemarrer)
graphe.add_node(relire)
graphe.add_edge(START, "redemarrer")
graphe.add_edge("redemarrer", "relire")
graphe.add_conditional_edges("relire", apres_lecture, ["redemarrer", END])
application = graphe.compile()

for pas in application.stream({"essais": 0, "marche": False}, stream_mode="updates"):
    print(pas)
print()
print(application.get_graph().draw_mermaid())
