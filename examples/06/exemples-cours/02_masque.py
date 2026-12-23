"""Génération contrainte, à la main : on interdit les jetons qui rendraient le texte invalide."""
import math

VALEURS = ['"basse"', '"moyenne"', '"haute"']
# Notes données par un modèle imaginaire à chaque jeton du vocabulaire, à chaque étape.
NOTES = [{'La': 4.0, '"': 2.5, 'haute': 2.0, '{': 1.0},
         {'crit': 3.5, 'haute': 3.0, 'moy': 1.0, 'basse': 0.5, 'enne': 0.0},
         {'"': 3.0, ' !': 3.2, 'enne': 0.0}]


def permis(debut, jeton):
    return any(valeur.startswith(debut + jeton) for valeur in VALEURS)


texte = ""
for notes in NOTES:
    print(f"\ndéjà écrit : {texte or '(rien)'}")
    total = sum(math.exp(note) for jeton, note in notes.items() if permis(texte, jeton))
    for jeton, note in sorted(notes.items(), key=lambda paire: -paire[1]):
        verdict = f"{math.exp(note) / total:4.0%}" if permis(texte, jeton) else "interdit"
        print(f"  {jeton:6} note {note:3.1f}  {verdict}")
    texte += max((j for j in notes if permis(texte, j)), key=notes.get)
print("\nrésultat :", texte)
