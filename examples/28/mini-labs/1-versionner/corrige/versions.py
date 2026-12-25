"""Donner un nom à l'ensemble : prompt, modèle, paramètres, index, jeu d'évaluation."""
import hashlib
import json

PIECES = ("prompt", "modele", "parametres", "index", "jeu")


def empreinte(texte):
    return hashlib.sha256(texte.encode()).hexdigest()


def nommer(pieces):
    """Douze caractères. Même contenu, même nom, sur toute machine."""
    if set(pieces) != set(PIECES):
        raise ValueError("il faut les cinq pièces, et rien d'autre")
    parties = [empreinte(json.dumps(pieces[p], sort_keys=True, ensure_ascii=False)) for p in PIECES]
    return empreinte("\n".join(parties))[:12]


def expliquer(ancienne, nouvelle):
    """Les pièces qui ont changé, dans l'ordre de PIECES."""
    return [p for p in PIECES if ancienne[p] != nouvelle[p]]


def comparables(ancienne, nouvelle):
    """Deux notes ne se comparent que si l'examen est le même."""
    return ancienne["jeu"] == nouvelle["jeu"]
