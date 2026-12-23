"""Lire la configuration depuis l'environnement, échouer tôt, ne jamais afficher un secret."""
import os
import sys
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Configuration:
    base: str
    modele: str
    cle: str = field(repr=False)  # Exclu de repr() : absent des journaux et des traces.

    @classmethod
    def depuis_environnement(cls, env=os.environ):
        manquantes = [nom for nom in ("LLM_BASE_URL", "LLM_API_KEY") if not env.get(nom)]
        if manquantes:
            raise SystemExit(f"configuration incomplète : {', '.join(manquantes)}")
        return cls(env["LLM_BASE_URL"].rstrip("/"), env.get("LLM_MODEL", "faux-llm-1"), env["LLM_API_KEY"])


if __name__ == "__main__":
    configuration = Configuration.depuis_environnement()
    print(configuration)
    print("clé présente :", bool(configuration.cle), file=sys.stderr)
