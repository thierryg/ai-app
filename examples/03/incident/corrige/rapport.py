"""Rapport d'usage quotidien d'un assistant."""
import os
from datetime import datetime
from zoneinfo import ZoneInfo

FUSEAU = ZoneInfo("Europe/Paris")  # Règle métier : la journée de l'équipe, où que tourne le programme.


def jour(horodatage):
    """Jour auquel ranger un appel, d'après son horodatage Unix."""
    return datetime.fromtimestamp(horodatage, FUSEAU).strftime("%Y-%m-%d")


def entete(equipe=None):
    return f"Rapport de {equipe or os.environ.get('EQUIPE', 'équipe non précisée')}"


def total(appels):
    return sum(a["jetons"] for a in appels)
