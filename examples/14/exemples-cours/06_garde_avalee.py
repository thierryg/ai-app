"""CrewAI : une garde qui lève une exception ordinaire n'arrête rien. Il faut l'exception prévue pour cela."""
import contextlib
import sys

import recite
from crewai import LLM, Agent, Crew, Task
from crewai.hooks import HookAborted, register_before_llm_call_hook, unregister_before_llm_call_hook


def essayer(exception):
    def garde(contexte):
        raise exception("budget épuisé")

    adresse, recues = recite.modele(recite.texte("C'est réparé."))
    agent = Agent(role="Exploitant", goal="Réparer", backstory="Prudent.", llm=LLM(model="recite", provider="openai", base_url=adresse, api_key="inutile"))
    register_before_llm_call_hook(garde)
    with contextlib.redirect_stdout(sys.stderr):
        try:
            resultat = Crew(agents=[agent], tasks=[Task(description="Répare le cache.", expected_output="Un bilan", agent=agent)]).kickoff().raw
        except Exception as erreur:
            resultat = f"arrêté par {type(erreur).__name__}"
    unregister_before_llm_call_hook(garde)
    print(f"{exception.__name__:<14} {len(recues)} appel(s) payé(s)   {resultat}")


essayer(RuntimeError)
essayer(HookAborted)
