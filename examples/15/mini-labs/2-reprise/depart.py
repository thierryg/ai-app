"""Enregistrer et restaurer un point de reprise, dans un simple fichier JSON."""
import json
import os
import pathlib


def enregistrer(chemin, etat):
    """Après une coupure, le fichier doit contenir l'ancien état OU le nouveau. Jamais un morceau."""
    # TODO 1 : cette version vide le fichier avant de l'écrire. Écrivez à côté, forcez sur le disque, puis renommez.
    pathlib.Path(chemin).write_text(json.dumps(etat, ensure_ascii=False), encoding="utf-8")


def restaurer(chemin):
    """L'état enregistré, ou un état neuf si le fichier n'existe pas."""
    # TODO 2
    return {"faites": [], "en_cours": None}


def conduire(chemin, etapes, agir):
    """Exécute les étapes (nom) qui restent. `agir(nom, cle)` a un effet : la clé reste la même après une reprise."""
    etat = restaurer(chemin)
    for nom in etapes:
        # TODO 3 : sauter les étapes faites ; enregistrer l'intention AVANT d'agir, et le résultat APRÈS.
        agir(nom, f"{nom}-1")
    return etat
