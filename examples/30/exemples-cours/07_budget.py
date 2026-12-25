"""Alerter sur ce qui compte : à quelle vitesse consomme-t-on le droit à l'erreur ?"""
OBJECTIF, JOURS = 0.999, 30                                        # 99,9 % de réponses justes, sur trente jours.
BUDGET = 1 - OBJECTIF

print(f"droit à l'erreur : {BUDGET:.1%} des requêtes, soit {JOURS * 24 * 60 * BUDGET:.0f} minutes de panne totale")
for erreurs in (0.0005, 0.001, 0.006, 0.0144, 1.0):
    vitesse = round(erreurs / BUDGET, 6)
    epuise = JOURS * 24 / vitesse
    geste = "réveiller" if vitesse >= 6 else "ouvrir un ticket" if vitesse >= 1 else "rien"
    print(f"{erreurs:7.2%} d'erreurs : {vitesse:6.1f} fois trop vite, budget épuisé en {epuise:6.1f} h → {geste}")
