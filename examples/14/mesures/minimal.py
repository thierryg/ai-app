"""Le plus petit agent possible dans chaque framework : un outil, une question. Que part-il vers le modèle ?

/venv/<nom>/bin/python minimal.py <nom>     nom : langgraph, pydantic, crewai, smolagents ou openai
"""
import contextlib
import json
import pathlib
import sys
import time

debut = time.perf_counter()
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "exemples-cours"))
import recite  # noqa: E402

CONSIGNE, QUESTION = "Tu es un exploitant prudent.", "Dans quel état est le cache ?"


def lire_etat(service: str) -> str:
    """Donne l'état d'un service.

    Args:
        service: nom du service
    """
    return "en panne"


def langgraph(adresse):
    from langchain_openai import ChatOpenAI
    from langgraph.prebuilt import create_react_agent
    agent = create_react_agent(ChatOpenAI(model="recite", base_url=adresse, api_key="x"), [lire_etat], prompt=CONSIGNE)
    return agent.invoke({"messages": [("user", QUESTION)]})["messages"][-1].content


def pydantic(adresse):
    from pydantic_ai import Agent
    from pydantic_ai.models.openai import OpenAIChatModel
    from pydantic_ai.providers.openai import OpenAIProvider
    modele = OpenAIChatModel("recite", provider=OpenAIProvider(base_url=adresse, api_key="x"))
    return Agent(modele, instructions=CONSIGNE, tools=[lire_etat]).run_sync(QUESTION).output


def crewai(adresse):
    from crewai import LLM, Agent, Crew, Task
    from crewai.tools import tool
    agent = Agent(role="Exploitant", goal="Répondre", backstory=CONSIGNE, tools=[tool(lire_etat)],
                  llm=LLM(model="recite", provider="openai", base_url=adresse, api_key="x"))
    return Crew(agents=[agent], tasks=[Task(description=QUESTION, expected_output="Une phrase", agent=agent)]).kickoff().raw


def smolagents(adresse):
    from smolagents import OpenAIServerModel, ToolCallingAgent, tool
    agent = ToolCallingAgent(tools=[tool(lire_etat)], model=OpenAIServerModel("recite", api_base=adresse, api_key="x"), instructions=CONSIGNE, verbosity_level=0)
    return agent.run(QUESTION)


def openai(adresse):
    from agents import Agent, OpenAIChatCompletionsModel, Runner, function_tool
    from openai import AsyncOpenAI
    modele = OpenAIChatCompletionsModel(model="recite", openai_client=AsyncOpenAI(base_url=adresse, api_key="x"))
    return Runner.run_sync(Agent(name="Exploitant", instructions=CONSIGNE, tools=[function_tool(lire_etat)], model=modele), QUESTION).final_output


if __name__ == "__main__":
    nom = sys.argv[1]
    fin = recite.outil("final_answer", answer="Le cache est en panne.") if nom == "smolagents" else recite.texte("Le cache est en panne.")
    adresse, recues = recite.modele(recite.outil("lire_etat", service="cache"), fin)
    with contextlib.redirect_stdout(sys.stderr):
        reponse = globals()[nom](adresse)
    premiere = recues[0]
    print(json.dumps({"framework": nom, "secondes": round(time.perf_counter() - debut, 1), "appels": len(recues), "reponse": reponse,
                      "caracteres": len(json.dumps(premiere, ensure_ascii=False)), "consigne": next((m["content"] for m in premiere["messages"] if m["role"] == "system"), ""),
                      "outils": [o["function"]["name"] for o in premiere.get("tools") or []],
                      "reglages": {c: v for c, v in premiere.items() if c not in ("messages", "tools")}}, ensure_ascii=False))
