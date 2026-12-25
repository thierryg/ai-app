"""Quel niveau pour quelle action ? On compare ce que coûte une erreur, et ce que coûte une attente."""
ACTIONS = {                                                        # par mois : nombre, taux d'erreur, minutes perdues par erreur, minutes d'attente d'un accord
    "relancer un service web": (400, 0.02, 5, 10),
    "arrêter un service": (20, 0.05, 240, 10),
    "purger des journaux": (30, 0.02, 60, 10),
    "effacer une base": (1, 0.05, 20000, 10),
}
VU = 0.7                                                           # Une personne attentive voit sept erreurs sur dix. Supposé, à mesurer chez vous.


def comparer(n, erreur, degat, attente):
    seul = n * erreur * degat
    surveille = n * erreur * (1 - VU) * degat + n * attente
    return seul, surveille


for nom, x in ACTIONS.items():
    seul, surveille = comparer(*x)
    print(f"{nom:26} seul : {seul:5.0f} min   avec accord : {surveille:5.0f} min   → {'laisser faire' if seul < surveille else 'demander'}")
