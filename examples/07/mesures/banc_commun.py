"""Accès aux jeux de cas, partagé par les scripts de mesure."""
import pathlib

import techniques

DONNEES = pathlib.Path(__file__).resolve().parent.parent / "donnees"


def cas(jeu):
    return techniques.banc.lire_jsonl(DONNEES / f"{jeu}.jsonl")
