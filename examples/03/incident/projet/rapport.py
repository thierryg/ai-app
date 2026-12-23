"""Rapport d'usage quotidien d'un assistant."""
import os
from datetime import datetime


def jour(horodatage):
    """Jour auquel ranger un appel, d'après son horodatage Unix."""
    return datetime.fromtimestamp(horodatage).strftime("%Y-%m-%d")


def entete():
    return f"Rapport de {os.environ['EQUIPE']}"


def total(appels):
    return sum(a["jetons"] for a in appels)
