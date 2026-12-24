"""Quels souvenirs rappeler ? Trois notes entre 0 et 1, additionnées : fraîcheur, importance, pertinence."""
SOUVENIRS = [  # texte, âge en heures, importance donnée à l'écriture (sur 10)
    ("Le serveur atlas a perdu ses données en mars", 5000, 9),
    ("Alice a pris un café", 1, 1),
    ("Atlas est sauvegardé chaque nuit", 300, 6),
    ("Alice préfère les réponses courtes", 2000, 7),
]


def mots(texte):
    return {m for m in texte.lower().replace("?", "").split() if len(m) > 3}


def noter(question, texte, age, importance):
    fraicheur = 0.995 ** age                                     # Un souvenir perd 0,5 % par heure.
    pertinence = len(mots(question) & mots(texte)) / len(mots(question))
    return fraicheur, importance / 10, pertinence


question = "Atlas est-il sauvegardé ?"
print(question, "\nfraîcheur  importance  pertinence   total")
for total, notes, texte in sorted(((sum(n), n, s[0]) for s in SOUVENIRS for n in [noter(question, *s)]), reverse=True):
    print(f"{notes[0]:>9.2f}{notes[1]:>12.2f}{notes[2]:>12.2f}{total:>8.2f}   {texte}")
