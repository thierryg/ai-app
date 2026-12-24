"""Pydantic AI : la sortie est un type. Une valeur invalide retourne au modèle, avec le motif du refus."""
import json
from typing import Literal

import recite
from pydantic import BaseModel, Field
from pydantic_ai import Agent
from pydantic_ai.models.openai import OpenAIChatModel
from pydantic_ai.providers.openai import OpenAIProvider


class Bilan(BaseModel):
    """Le compte rendu de la mission."""
    issue: Literal["resolu", "impossible"]
    minutes: int = Field(ge=0, le=60)


adresse, recues = recite.modele(recite.outil("final_result", issue="à peu près", minutes=90),
                                recite.outil("final_result", issue="resolu", minutes=12))
modele = OpenAIChatModel("recite", provider=OpenAIProvider(base_url=adresse, api_key="inutile"))
resultat = Agent(modele, output_type=Bilan, retries=2).run_sync("Répare le cache.")

print("requêtes envoyées :", len(recues))
print("ajouté à la seconde :")
for message in recues[1]["messages"][len(recues[0]["messages"]):]:
    print("  ", message["role"], "|", str(message.get("content") or json.dumps(message["tool_calls"][0]["function"], ensure_ascii=False))[:700])
print("résultat :", repr(resultat.output))
