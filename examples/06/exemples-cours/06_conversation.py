"""Une API de discussion n'a pas de mémoire : tout est renvoyé à chaque tour."""
CONSIGNE, QUESTION, REPONSE = 500, 100, 300          # En jetons.
PRIX_ENTREE, PRIX_CACHE, PRIX_SORTIE = 2.0, 0.2, 10.0  # Prix fictifs, en euros par million de jetons.

print("tour  entrée du tour  entrée cumulée   coût sans cache   avec cache")
cumul = sans = avec = deja_vu = 0
for tour in range(1, 41):
    entree = CONSIGNE + (tour - 1) * (QUESTION + REPONSE) + QUESTION
    cumul += entree
    sans += (entree * PRIX_ENTREE + REPONSE * PRIX_SORTIE) / 1e6
    avec += (deja_vu * PRIX_CACHE + (entree - deja_vu) * PRIX_ENTREE + REPONSE * PRIX_SORTIE) / 1e6
    deja_vu = entree
    if tour in (1, 10, 20, 40):
        print(f"{tour:4} {entree:15} {cumul:15} {sans:15.3f} € {avec:10.3f} €")
