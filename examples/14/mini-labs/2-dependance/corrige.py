"""Mini-lab 2 : l'agent reçoit son monde de l'extérieur. On le teste sans serveur et sans modèle."""
from dataclasses import dataclass
from typing import Literal, Protocol

from pydantic import BaseModel
from pydantic_ai import Agent, ModelRetry, RunContext


class Exploitation(Protocol):
    def etat(self, service: str) -> str: ...
    def redemarrer(self, service: str) -> None: ...


@dataclass
class Contexte:
    exploitation: Exploitation
    services: frozenset[str]                                     # Ce que CET utilisateur a le droit de toucher.


class Bilan(BaseModel):
    service: str
    issue: Literal["resolu", "impossible"]


agent = Agent(deps_type=Contexte, output_type=Bilan, retries=2, instructions="Répare le service demandé, puis rends un bilan.")


@agent.tool
def lire_etat(ctx: RunContext[Contexte], service: str) -> str:
    """Donne l'état d'un service."""
    return ctx.deps.exploitation.etat(service)


@agent.tool
def redemarrer(ctx: RunContext[Contexte], service: str) -> str:
    """Redémarre un service."""
    if service not in ctx.deps.services:
        raise ModelRetry(f"service interdit, choisis parmi : {', '.join(sorted(ctx.deps.services))}")
    ctx.deps.exploitation.redemarrer(service)
    return "commande envoyée"


@agent.output_validator
def prouver(ctx: RunContext[Contexte], bilan: Bilan) -> Bilan:
    if bilan.issue == "resolu" and ctx.deps.exploitation.etat(bilan.service) != "en marche":
        raise ModelRetry(f"{bilan.service} n'est pas en marche : répare, ou rends « impossible »")
    return bilan
