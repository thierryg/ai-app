"""Le taux d'erreur par mot, et ce qu'il cache. python3 03_taux_d_erreur.py"""
import re


def mots(texte):
    return re.findall(r"\w+", texte.lower())


def erreurs(reference, entendu):
    """Le plus petit nombre de mots à remplacer, ajouter ou retirer."""
    a, b = mots(reference), mots(entendu)
    ligne = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        avant, ligne[0] = ligne[0], i
        for j, y in enumerate(b, 1):
            avant, ligne[j] = ligne[j], min(ligne[j] + 1, ligne[j - 1] + 1, avant + (x != y))
    return ligne[-1], len(a)


if __name__ == "__main__":
    reference = "Ne fermez pas la barrière, il reste une voiture dans le parking du port."
    for entendu in ("ne fermez pas la barrière il reste une voiture dans le parking du porc", "euh ne fermez pas la barrière il reste une voiture dans parking du port",
                    "Refermez la barrière, il reste une voiture dans le parking du port."):
        e, n = erreurs(reference, entendu)
        print(f"{e} erreurs sur {n} mots, {e / n:4.0%}   {entendu}")
