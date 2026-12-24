"""L'agent du chapitre 13, en graphe LangGraph : trois nœuds, des arêtes conditionnelles, un état enregistré."""
import copy
import json
import os
import pathlib
import sys
from typing import Annotated, TypedDict

from langchain_core.messages import HumanMessage, SystemMessage, ToolMessage
from langchain_openai import ChatOpenAI
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "commun"))
import metier  # noqa: E402

REGLES = json.load(open(sys.argv[1], encoding="utf-8"))


class Etat(TypedDict):
    messages: Annotated[list, add_messages]                      # Réducteur : les nouveaux messages s'ajoutent.
    suivi: dict                                                  # Sans réducteur : la nouvelle valeur remplace l'ancienne.
    fin: dict | None
    arret: list | None                                           # Un frein a joué : état final et raison.


def construire(memoire):
    contrats, effets = metier.contrats()
    connus = {c["function"]["name"] for c in contrats}
    modele = ChatOpenAI(model=os.environ.get("LLM_MODEL") or "faux-llm-1", base_url=os.environ["LLM_BASE_URL"],
                        api_key=os.environ.get("LLM_API_KEY") or "inutile", temperature=0, max_tokens=700,
                        max_retries=0).bind_tools([*contrats, REGLES["terminer"]])

    def decider(etat):
        suivi = copy.deepcopy(etat["suivi"])                     # L'état reçu ne se modifie pas : on en rend un nouveau.
        try:
            metier.avant_appel(suivi)
        except metier.Arret as arret:
            return {"arret": [arret.etat, str(arret)]}
        message = modele.invoke(etat["messages"])
        suivi["jetons"] += (message.usage_metadata or {}).get("total_tokens", 0)
        if message.response_metadata.get("finish_reason") not in ("stop", "tool_calls"):
            return {"suivi": suivi, "arret": ["erreur", "réponse incomplète"]}
        return {"messages": [message], "suivi": suivi}

    def agir(etat):
        suivi, message, resultats, fin, frein = copy.deepcopy(etat["suivi"]), etat["messages"][-1], [], None, None
        illisibles = [a | {"args": None} for a in message.invalid_tool_calls]     # LangChain les range à part.
        try:
            if not message.tool_calls and not illisibles:
                metier.refuser(suivi, "aucun outil appelé")
                resultats.append(HumanMessage("Continue avec un outil, ou appelle « terminer »."))
            for appel in [*message.tool_calls, *illisibles]:
                if appel["name"] == "terminer":
                    fin = appel["args"] or {}
                    manque = metier.verifier(suivi, fin.get("issue"), fin.get("compte_rendu"))
                    contenu = json.dumps({"erreur": "mission non terminée", "conseil": manque} if manque else {"resultat": "ok"}, ensure_ascii=False)
                    fin = None if manque else fin
                else:
                    contenu = metier.executer(suivi, effets, connus, appel["name"], appel["args"])
                resultats.append(ToolMessage(contenu, tool_call_id=appel["id"]))
        except metier.Arret as arret:
            frein = [arret.etat, str(arret)]
        return {"messages": resultats, "suivi": suivi, "fin": fin, "arret": frein}

    graphe = StateGraph(Etat)
    graphe.add_node("decider", decider)
    graphe.add_node("agir", agir)
    graphe.add_edge(START, "decider")
    graphe.add_conditional_edges("decider", lambda etat: END if etat["arret"] else "agir", ["agir", END])
    graphe.add_conditional_edges("agir", lambda etat: END if etat["fin"] or etat["arret"] else "decider", ["decider", END])
    return graphe.compile(checkpointer=memoire)


def conduire(demande, suivi):
    graphe = construire(InMemorySaver())
    depart = {"messages": [SystemMessage(REGLES["consigne"]), HumanMessage(demande["tache"])], "suivi": suivi, "fin": None, "arret": None}
    reglage = {"configurable": {"thread_id": "mission"}, "recursion_limit": 2 * suivi["budget"]["tours"] + 5}
    etat = graphe.invoke(depart, reglage)
    suivi.update(etat["suivi"])
    if etat["arret"]:
        raise metier.Arret(*etat["arret"])
    return etat["fin"]["issue"], etat["fin"]["compte_rendu"]


if __name__ == "__main__":
    metier.servir(conduire)
