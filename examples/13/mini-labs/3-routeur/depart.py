"""Mini-lab 3 : envoyer chaque demande au bon spécialiste. Des règles d'abord, un modèle ensuite, un humain sinon."""
import json
import re

SPECIALISTES = ("reseau", "comptes", "materiel")
REGLES = [(r"\b(vpn|wi-?fi|réseau)\b", "reseau"), (r"\b(mot de passe|compte|verrouillé)\b", "comptes"), (r"\b[A-Z]{2}-\d{4}\b", "materiel")]


def router(demande, modele):
    """Rend (spécialiste, « regle » ou « modele » ou « humain »).

    modele(demande) rend un texte JSON : {"specialiste": "reseau", "confiance": 0.9}. Il peut se tromper de format.
    À écrire : une seule règle trouvée suffit. Sinon, demander au modèle. S'il doute (moins de 0,7), un humain décide.
    """
    avis = json.loads(modele(demande))
    return avis["specialiste"], "modele"
