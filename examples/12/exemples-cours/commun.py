"""Ce que les exemples partagent : les deux découpages, leurs vecteurs, les questions jugées."""
import array
import json
import math
import pathlib
import sys

DONNEES = pathlib.Path(__file__).resolve().parent.parent / "donnees"


def lire(nom):
    return [json.loads(ligne) for ligne in open(DONNEES / nom, encoding="utf-8")]


def vecteurs(nom, nombre):
    tous = array.array("f", (DONNEES / nom).read_bytes())
    if sys.byteorder == "big":
        tous.byteswap()
    pas = len(tous) // nombre
    return [tous[i:i + pas] for i in range(0, len(tous), pas)]


def produit(a, b):
    return math.sumprod(a, b)
