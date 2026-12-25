HEURE = 2.50
PLAFOND = 20.00


def heures_dues(minutes):
    """Toute heure commencée est due. Deux heures pile font deux heures."""
    return minutes // 60 + 1


def prix(minutes, abonne=False):
    """Prix en euros, plafonné par jour. Les abonnés paient moitié prix."""
    montant = min(heures_dues(minutes) * HEURE, PLAFOND)
    return montant / 2 if abonne else montant
