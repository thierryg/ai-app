"""Mini-lab 2 : mesurer un flux pendant qu'il passe, sans le retarder."""
import json


def mesurer(lignes, horloge, bilan):
    """lignes : le flux du serveur, ligne par ligne. horloge() rend des secondes. Rend le texte au fil de l'eau.

    À la fin du flux, bilan contient : premier_mot, duree, entree, cache, sortie, jetons_par_seconde (None si on ne sait pas).
    """
    debut = horloge()
    for ligne in lignes:
        if ligne.startswith("data: {"):
            morceau = json.loads(ligne[6:])
            for choix in morceau["choices"]:
                yield choix["delta"].get("content") or ""
