"""L'agent du chapitre 13, avec Pydantic AI : une fin typée, un validateur qui la refuse, des limites d'usage."""
import json
import os
import pathlib
import sys
from typing import Literal

from pydantic import BaseModel, Field
from pydantic_ai import Agent, ModelRetry, RunContext, Tool, ToolOutput
from pydantic_ai.exceptions import UsageLimitExceeded
from pydantic_ai.models.openai import OpenAIChatModel
from pydantic_ai.providers.openai import OpenAIProvider
from pydantic_ai.settings import ModelSettings
from pydantic_ai.usage import UsageLimits

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "commun"))
import metier  # noqa: E402

REGLES = json.load(open(sys.argv[1], encoding="utf-8"))


class Fin(BaseModel):
    issue: Literal["resolu", "impossible", "information"] = Field(
        description="resolu : tout marche, vérifié. impossible : hors de portée. information : question sans réparation.")
    compte_rendu: str = Field(min_length=1, description="Une ou deux phrases : la cause, ce qui a été fait, l'état constaté.")


def suivre(ctx):
    """Recopie dans le suivi les compteurs tenus par le framework."""
    ctx.deps["tours"], ctx.deps["jetons"] = ctx.usage.requests, ctx.usage.total_tokens


def construire(contrats, effets, modele=None):
    connus = {c["function"]["name"] for c in contrats}

    def outil(contrat):
        f = contrat["function"]

        def appeler(ctx: RunContext[dict], **arguments):
            suivre(ctx)
            return metier.executer(ctx.deps, effets, connus, f["name"], arguments)

        return Tool.from_schema(appeler, f["name"], f["description"], f["parameters"], takes_ctx=True, sequential=True)

    modele = modele or OpenAIChatModel(os.environ.get("LLM_MODEL") or "faux-llm-1", provider=OpenAIProvider(
        base_url=os.environ["LLM_BASE_URL"], api_key=os.environ.get("LLM_API_KEY") or "inutile"))
    agent = Agent(modele, deps_type=dict, instructions=REGLES["consigne"], tools=[outil(c) for c in contrats],
                  output_type=ToolOutput(Fin, name="terminer", description="Clôt la mission et rend le compte rendu."),
                  retries=metier.REFUS + 1, model_settings=ModelSettings(temperature=0, max_tokens=700))

    @agent.output_validator
    def prouver(ctx: RunContext[dict], fin: Fin) -> Fin:
        suivre(ctx)
        if manque := metier.verifier(ctx.deps, fin.issue, fin.compte_rendu):
            raise ModelRetry(manque)                             # Le framework renvoie ce texte au modèle.
        return fin

    return agent


def conduire(demande, suivi):
    contrats, effets = metier.contrats()
    b = suivi["budget"]
    try:
        fin = construire(contrats, effets).run_sync(demande["tache"], deps=suivi, usage_limits=UsageLimits(
            request_limit=b["tours"], total_tokens_limit=b["jetons"]), model_settings=ModelSettings(timeout=b["secondes"])).output
    except UsageLimitExceeded as erreur:
        raise metier.Arret("budget", str(erreur)) from erreur
    return fin.issue, fin.compte_rendu


if __name__ == "__main__":
    metier.servir(conduire)
