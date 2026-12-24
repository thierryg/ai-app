"""CrewAI : deux rôles, deux tâches. Que se disent-ils vraiment ? On lit les requêtes."""
import contextlib
import sys

import recite
from crewai import LLM, Agent, Crew, Process, Task

adresse, recues = recite.modele(recite.texte("Le disque du cache est plein."), recite.texte("Purger le disque, puis redémarrer le cache."))
llm = LLM(model="recite", provider="openai", base_url=adresse, api_key="inutile")
enqueteur = Agent(role="Enquêteur", goal="Trouver la cause", backstory="Vous lisez les journaux.", llm=llm)
redacteur = Agent(role="Rédacteur", goal="Écrire la consigne", backstory="Vous écrivez court.", llm=llm)
cause = Task(description="Pourquoi le cache est-il en panne ?", expected_output="La cause", agent=enqueteur)
consigne = Task(description="Écris la consigne de réparation.", expected_output="Deux gestes", agent=redacteur, context=[cause])
with contextlib.redirect_stdout(sys.stderr):                     # CrewAI écrit ses cadres sur la sortie standard.
    resultat = Crew(agents=[enqueteur, redacteur], tasks=[cause, consigne], process=Process.sequential).kickoff()

for numero, requete in enumerate(recues, 1):
    print(f"---- requête {numero}")
    for message in requete["messages"]:
        print(f"[{message['role']}] {message['content'].strip()}")
print("---- résultat :", resultat.raw)
