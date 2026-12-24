"""Mini-lab 1 : reconstruire un tableau à partir de mots et de coordonnées.

mots.json contient [gauche, haut, droite, bas, mot], extrait de bulletin.pdf par « pdftotext -bbox ».
"""
import json
import pathlib
import re

TRAITS = [57, 169, 299, 393.5, 538.5]           # Traits verticaux du tableau, de gauche à droite.
FUSIONS = [(1, 2, 330)]                         # Une cellule couvre les colonnes 1 et 2, au-dessus de la hauteur 330.
FIN_ENTETE = 350                                # Tout ce qui est plus haut appartient à l'en-tête.


def lignes(mots, tolerance=3):
    """Regroupe les mots posés à peu près à la même hauteur, puis les range de gauche à droite."""
    groupes = []
    for mot in sorted(mots, key=lambda m: m[1]):
        if groupes and abs(mot[1] - groupes[-1][0][1]) <= tolerance:
            groupes[-1].append(mot)
        else:
            groupes.append([mot])
    return [sorted(groupe) for groupe in groupes]


def colonne(mot, traits):
    """Le centre du mot décide : son bord peut toucher un trait."""
    centre = (mot[0] + mot[2]) / 2
    return sum(centre > trait for trait in traits[1:-1])


def entete(mots, traits, fusions):
    """Une étiquette par colonne. Le texte d'une cellule fusionnée est répété dans chaque colonne couverte."""
    etiquettes = [[] for _ in traits[1:]]
    for ligne in lignes(mots):
        for mot in ligne:
            ici = colonne(mot, traits)
            couvertes = [ici]
            for debut, fin, bas in fusions:
                if debut <= ici <= fin and mot[1] < bas:
                    couvertes = range(debut, fin + 1)
            for c in couvertes:
                etiquettes[c].append(mot[4])
    return [" ".join(e) for e in etiquettes]


def tableau(mots, traits=TRAITS, fusions=FUSIONS, fin_entete=FIN_ENTETE):
    resultat = [entete([m for m in mots if m[1] < fin_entete], traits, fusions)]
    for ligne in lignes([m for m in mots if m[1] >= fin_entete]):
        cellules = [[] for _ in traits[1:]]
        for mot in ligne:
            cellules[colonne(mot, traits)].append(mot[4])
        resultat.append([" ".join(c) for c in cellules])
    return resultat


def anomalies(table, formats):
    """formats : {colonne: motif}. Renvoie (ligne, colonne, valeur) pour chaque cellule vide ou mal formée."""
    return [(i, j, cellule) for i, ligne in enumerate(table[1:], 1) for j, cellule in enumerate(ligne)
            if not cellule or (j in formats and not re.fullmatch(formats[j], cellule))]


if __name__ == "__main__":
    table = tableau(json.loads((pathlib.Path(__file__).parent / "mots.json").read_text("utf-8")))
    for ligne in table:
        print("| " + " | ".join(ligne) + " |")
    FORMATS = {1: r"\d{1,2} \w+", 2: r"\d+ h( \d\d)?", 3: r"poste \d{4}"}
    print("anomalies :", anomalies(table, FORMATS))
    table[1][2] = "ah"                          # Ce que la reconnaissance de caractères a vraiment lu.
    print("avec l'erreur de lecture :", anomalies(table, FORMATS))
