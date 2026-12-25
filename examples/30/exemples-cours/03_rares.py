"""Un détecteur « juste à 99 % », et des pannes rares. Que vaut une alerte ?"""
RELEVES = 25 * 288                                                 # 25 mesures, une toutes les cinq minutes, pendant un jour.

for pannes in (720, 72, 7):
    for justesse in (0.99, 0.9999):
        vraies = pannes * justesse
        fausses = (RELEVES - pannes) * (1 - justesse)
        print(f"{pannes:3} relevés anormaux sur {RELEVES}, détecteur juste à {justesse:.2%} : {fausses:4.0f} fausses alertes, et {vraies / (vraies + fausses):4.0%} des alertes disent vrai")
