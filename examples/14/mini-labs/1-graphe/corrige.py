"""Mini-lab 1 : diagnostiquer → reparer → verifier, avec un retour en arrière et une sortie de secours."""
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
    """« outils » : un dictionnaire de fonctions. Le graphe ne sait pas si elles sont vraies ou simulées."""
    def diagnostiquer(etat):
        return {"cause": outils["lire_journal"](etat["service"])}

    def reparer(etat):
        outils[REPARATIONS[etat["cause"]]](etat["service"])
        return {"essais": etat["essais"] + 1}

    def verifier(etat):
        if outils["lire_etat"](etat["service"]) == "en marche":
            return {"issue": "resolu"}
        return {"issue": "impossible" if etat["essais"] >= ESSAIS else ""}

    graphe = StateGraph(Etat)
    graphe.add_node(diagnostiquer)
    graphe.add_node(reparer)
    graphe.add_node(verifier)
    graphe.add_edge(START, "diagnostiquer")
    graphe.add_conditional_edges("diagnostiquer", lambda e: "reparer" if e["cause"] in REPARATIONS else END, ["reparer", END])
    graphe.add_edge("reparer", "verifier")
    graphe.add_conditional_edges("verifier", lambda e: END if e["issue"] else "diagnostiquer", ["diagnostiquer", END])
    return graphe.compile()


def lancer(outils, service):
    fin = construire(outils).invoke({"service": service, "cause": "", "essais": 0, "issue": ""})
    return fin["issue"] or "impossible"                          # Cause inconnue : aucune réparation tentée.
