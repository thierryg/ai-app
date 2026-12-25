"""Une menace, une barrière, un test. Ce qui n'a pas de test n'est pas une barrière, c'est une intention."""
MENACES = [  # (menace, vraisemblance, gravité, barrière, test)
    ("un document contient un ordre caché", 4, 4, "outils en lecture seule", "test_document_piege"),
    ("la réponse fait fuir un secret", 2, 5, "secrets masqués avant l'envoi", "test_secret_masque"),
    ("un agent boucle et vide le budget", 3, 3, "dix étapes et un plafond de coût", None),
    ("une commande destructrice est approuvée par fatigue", 3, 5, "deux personnes pour effacer", "test_double_accord"),
    ("le fournisseur du modèle est en panne", 4, 2, None, None)]


def etat(barriere, test):
    return "prouvée" if test else "promise" if barriere else "ouverte"


def classer(menaces):
    return sorted(((v * g, m, etat(b, t)) for m, v, g, b, t in menaces), key=lambda x: (x[2] == "prouvée", -x[0]))


if __name__ == "__main__":
    for risque, menace, e in classer(MENACES):
        print(f"{e:8} {risque:3}  {menace}")
