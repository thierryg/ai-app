"""Quels cycles d'exploitation pour un projet ? Cinq questions, posées dans l'ordre."""
QUESTIONS = [("un logiciel en service", "DevOps"), ("un modèle que vous entraînez", "MLOps"), ("un modèle de langage", "LLMOps"), ("un programme qui agit seul", "AgentOps"),
             ("plus d'alertes que l'équipe n'en lit", "AIOps")]
PROJETS = {
    "site vitrine": [True, False, False, False, False],
    "prévision des stocks": [True, True, False, False, False],
    "assistant documentaire": [True, False, True, False, False],
    "agent de remédiation": [True, False, True, True, False],
    "notre plateforme": [True, True, True, True, True],
}
for projet, reponses in PROJETS.items():
    print(f"{projet:23}", ", ".join(cycle for (_, cycle), oui in zip(QUESTIONS, reponses) if oui))
