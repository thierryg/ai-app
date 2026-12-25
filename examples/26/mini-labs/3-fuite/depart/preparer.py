"""Prépare un jeu pour l'entraînement. Il contient TROIS fuites. Trouvez-les, réparez-les.

Une ligne : {"jour", "disque", "utilise", "ecrit", "tickets_ouverts_apres", "sature"}
`sature` : le disque dépasse 90 % dans les 7 jours qui suivent `jour`.
"""
import random


def preparer(lignes):
    """Rend (entraînement, test) : deux listes de {"jour", "disque", "x": {nom: valeur}, "sature"}."""
    moyenne = sum(l["utilise"] for l in lignes) / len(lignes)
    exemples = [{"jour": l["jour"], "disque": l["disque"], "sature": l["sature"],
                 "x": {"utilise": l["utilise"] - moyenne, "ecrit": l["ecrit"], "tickets": l["tickets_ouverts_apres"]}} for l in lignes]
    random.Random(0).shuffle(exemples)
    coupe = len(exemples) * 8 // 10
    return exemples[:coupe], exemples[coupe:]
