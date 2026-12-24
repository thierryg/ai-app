"""La reprise : le programme tombe au milieu d'un nœud. Que refait LangGraph au redémarrage ?"""
import pathlib
import tempfile
from typing import TypedDict

from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import END, START, StateGraph

EFFETS, COUPURE = [], [True]


class Etat(TypedDict):
    cause: str


def diagnostiquer(etat):
    EFFETS.append("diagnostic")
    return {"cause": "disque plein"}


def reparer(etat):
    EFFETS.append("purge du disque")                             # L'effet a eu lieu…
    if COUPURE.pop() if COUPURE else False:
        raise ConnectionError("coupure de courant")              # … et le programme tombe avant de l'enregistrer.
    return {}


graphe = StateGraph(Etat)
graphe.add_node(diagnostiquer)
graphe.add_node(reparer)
graphe.add_edge(START, "diagnostiquer")
graphe.add_edge("diagnostiquer", "reparer")
graphe.add_edge("reparer", END)
mission = {"configurable": {"thread_id": "mission-42"}}
base = str(pathlib.Path(tempfile.mkdtemp()) / "etats.sqlite")

with SqliteSaver.from_conn_string(base) as memoire:
    try:
        graphe.compile(checkpointer=memoire).invoke({"cause": ""}, mission)
    except ConnectionError as panne:
        print("panne   :", panne)
with SqliteSaver.from_conn_string(base) as memoire:              # Un autre programme, plus tard : seule la base reste.
    application = graphe.compile(checkpointer=memoire)
    enregistre = application.get_state(mission)
    print("reprise :", enregistre.values, "→ prochain nœud", enregistre.next)
    application.invoke(None, mission)                            # None : on ne recommence pas, on continue.
print("effets  :", EFFETS)
