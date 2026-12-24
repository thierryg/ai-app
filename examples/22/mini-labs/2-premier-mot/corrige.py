"""Mini-lab 2, corrigé."""
import json


def mesurer(lignes, horloge, bilan):
    """lignes : le flux du serveur, ligne par ligne. horloge() rend des secondes. Rend le texte au fil de l'eau."""
    debut = horloge()
    bilan |= dict.fromkeys(("premier_mot", "duree", "entree", "cache", "sortie", "jetons_par_seconde"))
    try:
        for ligne in lignes:
            if not ligne.startswith("data: {"):
                continue
            morceau = json.loads(ligne[6:])
            for choix in morceau["choices"]:
                texte = choix["delta"].get("content")
                if texte:                                 # Le premier morceau annonce le rôle, sans texte : il ne compte pas.
                    if bilan["premier_mot"] is None:
                        bilan["premier_mot"] = horloge() - debut
                    yield texte
            usage = morceau.get("usage")
            if usage:                                     # Le dernier morceau : aucun choix, mais les jetons.
                bilan |= {"entree": usage["prompt_tokens"], "sortie": usage["completion_tokens"],
                          "cache": (usage.get("prompt_tokens_details") or {}).get("cached_tokens")}
    finally:                                              # Même si le client part au milieu, ou si le serveur coupe.
        bilan["duree"] = horloge() - debut
        if bilan["sortie"] and bilan["sortie"] > 1 and bilan["premier_mot"] is not None:
            ecriture = bilan["duree"] - bilan["premier_mot"]
            bilan["jetons_par_seconde"] = round((bilan["sortie"] - 1) / ecriture, 1) if ecriture > 0 else None
