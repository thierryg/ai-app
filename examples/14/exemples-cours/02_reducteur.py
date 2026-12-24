"""Le réducteur : une annotation en trop ou en moins, et l'agent perd la mémoire."""
from operator import add
from typing import Annotated, TypedDict

from langgraph.graph import END, START, StateGraph


class SansReducteur(TypedDict):
    messages: list


class AvecReducteur(TypedDict):
    messages: Annotated[list, add]


for schema in (SansReducteur, AvecReducteur):
    graphe = StateGraph(schema)
    graphe.add_node("lire", lambda etat: {"messages": ["état : en panne"]})
    graphe.add_node("agir", lambda etat: {"messages": [f"redémarré, après avoir vu {len(etat['messages'])} message(s)"]})
    graphe.add_edge(START, "lire")
    graphe.add_edge("lire", "agir")
    graphe.add_edge("agir", END)
    print(schema.__name__, graphe.compile().invoke({"messages": ["Répare le cache."]})["messages"])
