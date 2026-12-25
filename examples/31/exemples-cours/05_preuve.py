"""Une remarque convaincante, un défaut imaginaire. Un test tranche : il doit passer avant et échouer après."""
AVANT = "def remise(prix):\n    return prix * 0.9\n"
APRES = "def remise(prix, taux=0.1):\n    return prix * (1 - taux)\n"
FAUTIF = "def remise(prix, taux=0.1):\n    return prix * taux\n"


def passe(code, test):
    espace = {}
    try:
        exec(code + test, espace)                              # Nos propres lignes. Le code d'un modèle irait dans un conteneur.
        return True
    except Exception:
        return False


def juger(avant, apres, test):
    if not passe(avant, test):
        return "écartée : le test échoue déjà avant"
    return "écartée : le test passe encore après" if passe(apres, test) else "PROUVÉE"


print("« la remise par défaut a changé »        ", juger(AVANT, APRES, "assert round(remise(100), 2) == 90"))
print("la même, sur une modification fautive    ", juger(AVANT, FAUTIF, "assert round(remise(100), 2) == 90"))
print("« remise(None) plante »                  ", juger(AVANT, APRES, "assert remise(None) == 0"))
