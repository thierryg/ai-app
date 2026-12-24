"""Pourquoi un agent de 20 tours coûte bien plus que deux fois un agent de 10 : il relit tout, à chaque tour."""
FIXE, PAR_TOUR, ECRIT = 1100, 150, 40        # Consigne et contrats ; appel et résultat ajoutés ; jetons écrits.

print("tours   lus au dernier tour   lus en tout   écrits")
for tours in (1, 5, 10, 20, 40):
    lus = [FIXE + PAR_TOUR * t for t in range(tours)]
    print(f"{tours:>5} {lus[-1]:>21} {sum(lus):>13} {tours * ECRIT:>8}")
print("\nTout décider d'avance, puis exécuter sans relire : deux appels au modèle, quel que soit le nombre d'outils.")
print(f"  10 outils : {2 * FIXE + 10 * PAR_TOUR} jetons lus au lieu de {sum(FIXE + PAR_TOUR * t for t in range(10))}")
