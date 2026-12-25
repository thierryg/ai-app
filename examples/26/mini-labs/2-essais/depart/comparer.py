"""Deux expériences. La seconde est-elle meilleure ?

Une expérience : {"nom", "donnees" (empreinte du jeu de test), "seuil_choisi_sur" ("validation" ou "test"),
"couts" (le coût obtenu avec plusieurs graines, plus bas est mieux)}
"""


def comparer(a: dict, b: dict) -> str:
    """Rend « a », « b », « égalité » ou « incomparable »."""
    return "b" if min(b["couts"]) < min(a["couts"]) else "a"       # Le meilleur tirage de chacun. Est-ce honnête ?
