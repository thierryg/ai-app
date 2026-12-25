"""Une consigne longue se paie à chaque question. Une adaptation se paie une fois. Où se croisent-elles ?

    python3 01_decider.py
Les prix sont des hypothèses, à remplacer par les vôtres.
"""
PRIX_JETON = 0.30 / 1e6                                            # Euros par jeton lu, sur un petit modèle loué.
HEURE = 60                                                         # Euros l'heure de travail, charges comprises.

LUS = {"consigne et 4 exemples": 412, "recherche de 6 exemples": 525, "adapté": 48}
# Heures pour commencer, puis heures par mois pour tenir à jour.
EFFORT = {"consigne et 4 exemples": (8, 1), "recherche de 6 exemples": (24, 2), "adapté": (60, 6)}
MOIS = 12


def cout(facon, par_mois):
    depart, suivi = EFFORT[facon]
    return HEURE * (depart + suivi * MOIS) + LUS[facon] * PRIX_JETON * par_mois * MOIS


if __name__ == "__main__":
    print(f"{'lignes par mois':>16}" + "".join(f"{f:>26}" for f in LUS))
    for n in (10_000, 1_000_000, 100_000_000):
        print(f"{n:16,}".replace(",", " ") + "".join(f"{cout(f, n):22,.0f} €  ".replace(",", " ") for f in LUS))
    a, c = "adapté", "consigne et 4 exemples"
    travail = HEURE * ((EFFORT[a][0] - EFFORT[c][0]) / MOIS + EFFORT[a][1] - EFFORT[c][1])
    seuil = travail / ((LUS[c] - LUS[a]) * PRIX_JETON)
    print(f"\nl'adaptation devient moins chère à partir de {seuil:,.0f} lignes par mois".replace(",", " "))
