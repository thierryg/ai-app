"""Joue les cinq messages. python3 essayer.py depart|corrige"""
import importlib
import pathlib
import sys

import numpy as np

ICI = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(ICI), str(ICI.parents[1] / "workflows/assistant"), str(ICI.parents[1] / "exemples-cours")]
import voix  # noqa: E402

erreurs = importlib.import_module("03_taux_d_erreur").erreurs
MESSAGES = [("Bonjour, la barrière du parking des Halles est bloquée.", None, "Halles"), ("Bonjour, je voudrais un abonnement pour le parking du Port.", 12, "abonnement"),
            ("Ne débitez pas ma carte, je n'ai pas pu entrer.", 10, "pas"), ("Mon dossier porte le numéro quatre cent douze.", 8, "412")]


def messages():
    for i, (texte, decibels, mot) in enumerate(MESSAGES):
        son = voix.parler(texte, "siwis", vivante=False)       # Toujours le même son : seuls vos réglages changent.
        yield texte, mot, son if decibels is None else voix.bruiter(son, decibels, i, "brouhaha")
    yield None, None, (np.random.default_rng(9).standard_normal(voix.CADENCE * 4) * 0.05).astype(np.float32)


def essayer(module):
    comprendre, r = importlib.import_module(module).comprendre, []
    for attendu, mot, son in messages():
        texte = comprendre(son)
        faux, n = erreurs(attendu, texte or "") if attendu else (len((texte or "").split()), 1)
        juste = texte is None if attendu is None else mot.lower() in (texte or "").lower()
        r.append(juste)
        print(f"{'juste' if juste else 'FAUX ':6}{faux} erreurs   attendu : {attendu or '(personne)'}\n{'':19}entendu : {'(personne)' if texte is None else texte or '(texte vide)'}")
    print(f"{sum(r)} messages compris sur {len(r)}")
    return r


if __name__ == "__main__":
    sys.exit(not all(essayer(sys.argv[1])))
