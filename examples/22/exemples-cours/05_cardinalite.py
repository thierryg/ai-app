"""Une étiquette de trop, et le magasin de métriques s'effondre. Comptons les séries avant de les créer."""
CASES = 14 + 3                                            # Un histogramme : quatorze cases, « +Inf », la somme et le nombre.
etiquettes = {"modèle": 3, "outil": 12, "erreur": 6}

series = CASES
print(f"une métrique sans étiquette    {series:>12,}".replace(",", " "))
for nom, valeurs in etiquettes.items():
    series *= valeurs
    print(f"× {valeurs:<3} valeurs de « {nom} »".ljust(31) + f"{series:>12,}".replace(",", " "))
series *= 5000
print("× 5000 conversations par jour".ljust(31) + f"{series:>12,}".replace(",", " "))
print("Le numéro de conversation va dans la trace et dans le journal. Jamais dans une métrique.")
