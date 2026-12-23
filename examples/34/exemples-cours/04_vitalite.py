"""Déduire l'état d'un projet de faits observables, avec un état « inconnu » assumé."""
import datetime

SEUIL_JOURS = 180


def etat(archive, dernier_envoi, aujourd_hui):
    if archive is None or dernier_envoi is None:
        return "inconnu"
    if archive:
        return "archivé"
    age = (datetime.date.fromisoformat(aujourd_hui) - datetime.date.fromisoformat(dernier_envoi)).days
    return "peu actif" if age > SEUIL_JOURS else "actif"


# Relevé fait sur GitHub le 23 décembre 2026.
RELEVE = [("langchain-ai/langgraph", False, "2026-12-22"), ("FoundationAgents/MetaGPT", False, "2026-01-21"),
          ("NVIDIA/NeMo-Agent-Toolkit", True, "2026-12-08"), ("depot/injoignable", None, None)]

if __name__ == "__main__":
    for depot, archive, envoi in RELEVE:
        print(f"{depot:<28}{envoi or 'aucune réponse':<16}{etat(archive, envoi, '2026-12-23')}")
