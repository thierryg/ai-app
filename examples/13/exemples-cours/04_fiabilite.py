"""Une étape réussit 95 fois sur 100. Et une mission de vingt étapes ? Et huit missions de suite ?"""
print("étapes   " + "".join(f"{p:>8.1%}" for p in (0.90, 0.95, 0.99, 0.999)))
for n in (1, 5, 10, 20, 50):
    print(f"{n:>6}   " + "".join(f"{p ** n:>8.0%}" for p in (0.90, 0.95, 0.99, 0.999)))

print("\nAvec une vérification qui détecte l'échec et permet un second essai, à 95 % :")
p = 0.95
for n in (10, 20, 50):
    print(f"{n:>6}   {p ** n:>8.0%}  →  {(1 - (1 - p) ** 2) ** n:>4.0%}")

print("\nUn agent réussit une mission 8 fois sur 10. Réussir la même mission k fois de suite :")
print("   " + "  ".join(f"k={k} : {0.8 ** k:.0%}" for k in (1, 2, 4, 8)))
