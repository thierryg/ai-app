"""Un nœud modifie l'état reçu, au lieu d'en rendre un nouveau. Le programme tombe. Qu'a enregistré LangGraph ?"""
import pathlib
import tempfile
import time
from typing import TypedDict

from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import END, START, StateGraph


class Etat(TypedDict):
    suivi: dict


def tours_enregistres(copier, durabilite):
    def decider(etat):
        suivi = dict(etat["suivi"]) if copier else etat["suivi"]
        suivi["tours"] += 1
        time.sleep(0.3)                                          # Le modèle réfléchit…
        raise ConnectionError("coupure")                         # … et le programme tombe : ce nœud n'a jamais fini.

    graphe = StateGraph(Etat)
    graphe.add_node(decider)
    graphe.add_edge(START, "decider")
    graphe.add_edge("decider", END)
    base, mission = str(pathlib.Path(tempfile.mkdtemp()) / "etats.sqlite"), {"configurable": {"thread_id": "m"}}
    with SqliteSaver.from_conn_string(base) as memoire:
        try:
            graphe.compile(checkpointer=memoire).invoke({"suivi": {"tours": 0}}, mission, durability=durabilite)
        except ConnectionError:
            pass
    with SqliteSaver.from_conn_string(base) as memoire:
        return graphe.compile(checkpointer=memoire).get_state(mission).values["suivi"]["tours"]


for copier in (False, True):
    for durabilite in ("async", "sync"):                         # « async » est le réglage par défaut.
        print(f"{'copie' if copier else 'en place':<9} {durabilite:<6} {[tours_enregistres(copier, durabilite) for _ in range(5)]}")
