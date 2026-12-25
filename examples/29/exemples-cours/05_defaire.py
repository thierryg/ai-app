"""Défaire dans le mauvais ordre. Deux réglages de la même limite, puis deux façons de revenir."""
fait, limite = [], 448
for nouvelle in (576, 704):
    fait.append(limite)                                            # On note l'état d'avant, pas l'état d'après.
    limite = nouvelle
print("après deux réglages :", limite)
for nom, ordre in (("dans l'ordre où c'est arrivé", fait), ("du dernier au premier", fait[::-1])):
    for avant in ordre:
        limite = avant
    print(f"défaire {nom:30} → {limite} {'(juste)' if limite == 448 else '(FAUX : il fallait 448)'}")
