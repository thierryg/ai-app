"""Deux expériences. La seconde est-elle meilleure ?"""
from statistics import mean


def comparer(a: dict, b: dict) -> str:
    # Autre examen, ou réponses vues avant l'examen : aucune comparaison possible.
    if a["donnees"] != b["donnees"] or "test" in (a["seuil_choisi_sur"], b["seuil_choisi_sur"]):
        return "incomparable"
    if min(len(a["couts"]), len(b["couts"])) < 3:          # Un seul tirage : c'est peut-être la chance.
        return "incomparable"
    bon, autre = sorted((a, b), key=lambda e: mean(e["couts"]))
    ecart = mean(autre["couts"]) - mean(bon["couts"])
    hasard = max(max(e["couts"]) - min(e["couts"]) for e in (a, b))
    if ecart <= hasard:                                    # Changer de graine fait bouger autant que changer d'idée.
        return "égalité"
    return "a" if bon is a else "b"
