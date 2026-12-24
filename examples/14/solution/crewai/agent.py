"""L'agent du chapitre 13, avec CrewAI : un rôle, une tâche, un garde-fou qui refuse une fin sans preuve."""
import json
import os
import pathlib
import sys
from typing import Any

from crewai import LLM, Agent, Crew, Task
from crewai.hooks import HookAborted, register_before_llm_call_hook
from crewai.tools import BaseTool
from crewai.utilities.pydantic_schema_utils import create_model_from_schema

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "commun"))
import metier  # noqa: E402

REGLES = json.load(open(sys.argv[1], encoding="utf-8"))
MISSION = {}                                                     # Les crochets sont globaux : une mission à la fois.


@register_before_llm_call_hook
def controler(contexte):
    suivi, llm = MISSION["suivi"], MISSION["llm"]
    suivi["jetons"] = llm.get_token_usage_summary().total_tokens
    try:
        if "arret" in MISSION:
            raise MISSION["arret"]
        metier.avant_appel(suivi)
    except metier.Arret as arret:                                # Toute autre exception serait affichée, puis ignorée.
        MISSION["arret"] = arret
        raise HookAborted(str(arret)) from arret


class Outil(BaseTool):
    contexte: Any = None

    def _run(self, **arguments):
        suivi, effets, connus = self.contexte
        if self.name == "terminer":
            return json.dumps(arguments, ensure_ascii=False)     # La réponse finale : le garde-fou la jugera.
        try:
            return metier.executer(suivi, effets, connus, self.name, arguments)
        except metier.Arret as arret:                            # CrewAI avale les exceptions d'un outil :
            MISSION["arret"] = arret                             # on la garde, et le crochet la relancera.
            return str(arret)


def outiller(contrat, contexte):
    f = contrat["function"]
    return Outil(name=f["name"], description=f["description"], contexte=contexte,
                 args_schema=create_model_from_schema(f["parameters"] | {"title": f["name"]}),
                 result_as_answer=f["name"] == "terminer",
                 cache_function=lambda *_: False)                # Sinon CrewAI rend l'ANCIEN état d'un service réparé.


def conduire(demande, suivi):
    contrats, effets = metier.contrats()
    contexte = suivi, effets, {c["function"]["name"] for c in contrats}
    llm = LLM(model=os.environ.get("LLM_MODEL") or "faux-llm-1", provider="openai", base_url=os.environ["LLM_BASE_URL"],
              api_key=os.environ.get("LLM_API_KEY") or "inutile", temperature=0, max_tokens=700,
              context_window_size=int(os.environ.get("CONTEXTE", "12288")))
    MISSION.clear()
    MISSION.update(suivi=suivi, llm=llm)

    def prouver(sortie):
        try:
            fin = json.loads(sortie.raw)
            manque = metier.verifier(suivi, fin.get("issue"), fin.get("compte_rendu"))
        except (ValueError, AttributeError):
            manque = "appelle « terminer » pour finir"
            metier.refuser(suivi, manque)
        return (False, manque) if manque else (True, sortie.raw)

    exploitant = Agent(role="Exploitant", goal="Remettre les services en marche, et le prouver", backstory=REGLES["consigne"],
                       llm=llm, tools=[outiller(c, contexte) for c in [*contrats, REGLES["terminer"]]], cache=False,
                       max_iter=suivi["budget"]["tours"] + 5, max_retry_limit=0, verbose=False)
    tache = Task(description=demande["tache"], expected_output="Un appel à l'outil « terminer »", agent=exploitant,
                 guardrail=prouver, guardrail_max_retries=metier.REFUS + 1)
    try:
        fin = json.loads(Crew(agents=[exploitant], tasks=[tache], cache=False, verbose=False).kickoff().raw)
    except Exception as erreur:
        raise MISSION.get("arret", erreur)
    finally:
        suivi["jetons"] = llm.get_token_usage_summary().total_tokens
    return fin["issue"], fin["compte_rendu"]


if __name__ == "__main__":
    metier.servir(conduire)
