"""Mini-lab 2, corrigé."""
OBLIGATOIRES = ("objectif", "service", "cause", "depuis", "preuve", "interdits")


def transmettre(dossier):
    panne = min(dossier["pannes"], key=lambda p: p["depuis"])    # La première : les autres en découlent, ou attendront leur tour.
    return {"objectif": f"Rétablir {panne['service']}", "service": panne["service"], "cause": panne["cause"], "depuis": panne["depuis"],
            "preuve": panne["preuve"],                           # Le texte exact, pas un résumé : l'autre pourra vérifier.
            "interdits": list(dossier["interdits"]), "enquete": dossier["enquete"]}      # Un numéro, pour retrouver le reste si besoin.


def manque(message):
    # Une liste d'interdits vide est une information. Un champ absent n'en est pas une.
    return [c for c in OBLIGATOIRES if c not in message or message[c] in (None, "")]
