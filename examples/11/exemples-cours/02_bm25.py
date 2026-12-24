"""BM25 sur trois documents, terme par terme, tel qu'on le calcule au tableau."""
import math

DOCUMENTS = {"A": "le disque du serveur est plein", "B": "le serveur le plus ancien", "C": "le disque dur externe"}
QUESTION = "le disque plein"
K1, B = 1.2, 0.75

sacs = {nom: texte.split() for nom, texte in DOCUMENTS.items()}
moyenne = sum(map(len, sacs.values())) / len(sacs)
print(f"longueur moyenne : {moyenne:.0f} mots")

total = dict.fromkeys(sacs, 0.0)
for mot in QUESTION.split():
    presents = sum(mot in sac for sac in sacs.values())
    rarete = math.log(1 + (len(sacs) - presents + 0.5) / (presents + 0.5))
    print(f"« {mot} » : dans {presents} document(s), rareté {rarete:.3f}")
    for nom, sac in sacs.items():
        n = sac.count(mot)
        gain = rarete * n * (K1 + 1) / (n + K1 * (1 - B + B * len(sac) / moyenne))
        total[nom] += gain
        if n:
            print(f"    {nom} : présent {n} fois, apporte {gain:.3f}")
print("scores :", {nom: round(s, 3) for nom, s in sorted(total.items(), key=lambda s: -s[1])})

print("\nRépéter un mot rapporte de moins en moins (document de longueur moyenne) :")
print("  ".join(f"{n} fois : {n * (K1 + 1) / (n + K1):.2f}" for n in (1, 2, 5, 20, 100)), f"  plafond : {K1 + 1}")
