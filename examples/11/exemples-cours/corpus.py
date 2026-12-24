"""Lecture du corpus et des questions, avec leurs vecteurs, pour les exemples de ce dossier."""
import array
import json
import pathlib
import sys

DONNEES = pathlib.Path(__file__).resolve().parent.parent / "donnees"


def lire(nom):
    return [json.loads(l) for l in (DONNEES / f"{nom}.jsonl").read_text("utf-8").splitlines()]


def vecteurs(nom, dimension=1024):
    brut = array.array("f", (DONNEES / f"{nom}.f32").read_bytes())
    if sys.byteorder == "big":
        brut.byteswap()
    return [brut[i:i + dimension] for i in range(0, len(brut), dimension)]
