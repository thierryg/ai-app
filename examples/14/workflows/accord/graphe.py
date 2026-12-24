"""Le graphe de l'atelier, avec deux ajouts : une personne approuve chaque réparation, et l'état survit à une coupure."""
import copy
import json
import operator
import os
import pathlib
import sys
from typing import Annotated, TypedDict

from langchain_core.messages import HumanMessage, SystemMessage, ToolMessage
from langchain_openai import ChatOpenAI
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
from langgraph.types import interrupt

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "solution/commun"))
import metier  # noqa: E402

REFUS = json.dumps({"erreur": "refusé par une personne", "conseil": "Propose autre chose, ou termine avec « impossible »."}, ensure_ascii=False)


class Etat(TypedDict):
    messages: Annotated[list, add_messages]
    chemin: Annotated[list, operator.add]                        # Les nœuds traversés, dans l'ordre.
    suivi: dict
    accord: bool
    fin: dict | None


def depart(tache, consigne):
    return {"messages": [SystemMessage(consigne), HumanMessage(tache)], "chemin": [], "accord": False, "fin": None,
            "suivi": metier.commencer({"secondes": 86400})}      # Une personne peut répondre demain.


def construire(regles, memoire):
    contrats, effets = metier.contrats()
    connus = {c["function"]["name"] for c in contrats}
    modele = ChatOpenAI(model=os.environ["LLM_MODEL"], base_url=os.environ["LLM_BASE_URL"], api_key=os.environ.get("LLM_API_KEY") or "inutile",
                        temperature=0, max_tokens=700, max_retries=1).bind_tools([*contrats, regles["terminer"]])

    def decider(etat):
        suivi = copy.deepcopy(etat["suivi"])                     # L'état reçu ne se modifie pas : on en rend un nouveau.
        try:
            metier.avant_appel(suivi)
        except metier.Arret as arret:
            return {"chemin": ["decider"], "fin": {"issue": arret.etat, "compte_rendu": str(arret)}}
        message = modele.invoke(etat["messages"])
        suivi["jetons"] += (message.usage_metadata or {}).get("total_tokens", 0)
        return {"messages": [message], "suivi": suivi, "accord": False, "chemin": ["decider"]}

    def approuver(etat):
        """Rien avant « interrupt » : à la reprise, LangGraph rejoue ce nœud depuis sa première ligne."""
        demandes = [{"outil": a["name"], **a["args"]} for a in etat["messages"][-1].tool_calls if a["name"] in effets]
        return {"accord": bool(interrupt(demandes)), "chemin": ["approuver"]}

    def agir(etat):
        suivi, message, resultats, fin = copy.deepcopy(etat["suivi"]), etat["messages"][-1], [], None
        try:
            if not message.tool_calls:
                metier.refuser(suivi, "aucun outil appelé")
                resultats = [HumanMessage("Continue avec un outil, ou appelle « terminer ».")]
            for appel in message.tool_calls:
                if appel["name"] == "terminer":
                    issue, texte = appel["args"].get("issue"), appel["args"].get("compte_rendu")
                    manque = metier.verifier(suivi, issue, texte)
                    contenu = json.dumps({"erreur": manque} if manque else {"resultat": "ok"}, ensure_ascii=False)
                    fin = None if manque else {"issue": issue, "compte_rendu": texte}
                elif appel["name"] in effets and not etat["accord"]:
                    metier.noter(suivi, "agir", outil=appel["name"], arguments=appel["args"], statut="refusé")
                    contenu = REFUS
                else:
                    contenu = metier.executer(suivi, effets, connus, appel["name"], appel["args"])
                resultats.append(ToolMessage(contenu, tool_call_id=appel["id"]))
        except metier.Arret as arret:
            fin = {"issue": arret.etat, "compte_rendu": str(arret)}
        return {"messages": resultats, "suivi": suivi, "fin": fin, "chemin": ["agir"]}

    def apres_decision(etat):
        if etat["fin"]:
            return END
        return "approuver" if any(a["name"] in effets for a in etat["messages"][-1].tool_calls) else "agir"

    graphe = StateGraph(Etat)
    for noeud in (decider, approuver, agir):
        graphe.add_node(noeud)
    graphe.add_edge(START, "decider")
    graphe.add_conditional_edges("decider", apres_decision, ["approuver", "agir", END])
    graphe.add_edge("approuver", "agir")
    graphe.add_conditional_edges("agir", lambda etat: END if etat["fin"] else "decider", ["decider", END])
    return graphe.compile(checkpointer=memoire)


def reglage(mission):
    return {"configurable": {"thread_id": mission}, "recursion_limit": 100}


def lire(application, mission):
    """L'état d'une mission, tel que la base le connaît."""
    photo = application.get_state(reglage(mission))
    if not photo.values:
        return None
    suivi = photo.values["suivi"]
    return {"mission": mission, "tache": photo.values["messages"][1].content, "suivant": list(photo.next), "chemin": photo.values["chemin"],
            "attente": [i.value for i in photo.interrupts], "fin": photo.values["fin"], "journal": suivi["journal"], "tours": suivi["tours"], "jetons": suivi["jetons"]}
