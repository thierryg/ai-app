"""Mini-lab 3 : envoyer chaque demande au bon spécialiste. Des règles d'abord, un modèle ensuite, un humain sinon."""
import json
import re

SPECIALISTES = ("reseau", "comptes", "materiel")
REGLES = [(r"\b(vpn|wi-?fi|réseau)\b", "reseau"), (r"\b(mot de passe|compte|verrouillé)\b", "comptes"), (r"\b[A-Z]{2}-\d{4}\b", "materiel")]


def router(demande, modele):
    """Rend (spécialiste, « regle » ou « modele » ou « humain »)."""
    trouves = {nom for motif, nom in REGLES if re.search(motif, demande, re.I)}
    if len(trouves) == 1:                                       # Une seule règle : inutile de payer un modèle.
        return trouves.pop(), "regle"
    try:
        avis = json.loads(modele(demande))
        if avis["specialiste"] in SPECIALISTES and avis["confiance"] >= 0.7:
            return avis["specialiste"], "modele"
    except (ValueError, KeyError, TypeError):
        pass                                                    # Un avis illisible vaut un doute.
    return "humain", "humain"
