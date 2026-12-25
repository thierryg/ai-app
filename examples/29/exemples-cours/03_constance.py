"""Réussir une fois, ou réussir à chaque fois ? La chance que k missions de suite soient toutes réussies."""
for p in (0.99, 0.95, 0.90, 0.75):
    print(f"réussite {p:.0%} :  " + "   ".join(f"{k:3} de suite {p ** k:4.0%}" for k in (1, 8, 20, 100)))
