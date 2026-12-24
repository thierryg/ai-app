"""Ce que coûte une conversation de 60 échanges, selon ce que l'on renvoie au modèle à chaque tour."""
ECHANGE = 150                                                    # Jetons d'une question et de sa réponse.
RESUME = 200
FENETRE = 6                                                      # Derniers échanges gardés entiers.


def tout(tour):
    return tour * ECHANGE


def fenetre(tour):
    return min(tour, FENETRE) * ECHANGE


def resume(tour):
    return fenetre(tour) + (RESUME if tour > FENETRE else 0)


print("échange    tout   fenêtre   résumé + fenêtre")
for tour in (1, 10, 30, 60):
    print(f"{tour:>7}{tout(tour):>8}{fenetre(tour):>10}{resume(tour):>12}")
print("  somme" + "".join(f"{sum(f(t) for t in range(1, 61)):>{largeur}}" for f, largeur in ((tout, 8), (fenetre, 10), (resume, 12))))
# Le résumé se paie aussi : un appel tous les 6 échanges, qui lit l'ancien résumé et les 6 échanges, et en écrit un nouveau.
appels = (60 - FENETRE) // FENETRE
print(f"écrire les résumés : {appels} appels, {appels * (RESUME + FENETRE * ECHANGE + RESUME)} jetons")
