"""Mini-lab 2 : trouver les doublons et les quasi-doublons du corpus, et choisir lequel garder."""
import hashlib
import pathlib
import re

DONNEES = pathlib.Path(__file__).parent.parent.parent / "donnees"


def normaliser(texte):
    """Deux textes qui ne diffèrent que par la casse, les espaces ou la ponctuation sont les mêmes."""
    return " ".join(re.findall(r"\w+", texte.lower()))


def empreinte(texte):
    return hashlib.sha256(normaliser(texte).encode()).hexdigest()


def bardeaux(texte, taille=5):
    mots = normaliser(texte).split()
    return {" ".join(mots[i:i + taille]) for i in range(max(1, len(mots) - taille + 1))}


def jaccard(a, b):
    return len(a & b) / len(a | b)


def paires(textes, seuil):
    """textes : {nom: texte}. Renvoie [(nom, nom, ressemblance)] au-dessus du seuil, noms triés."""
    ensembles = {nom: bardeaux(texte) for nom, texte in sorted(textes.items())}
    noms = list(ensembles)
    return [(a, b, r) for i, a in enumerate(noms) for b in noms[i + 1:]
            if (r := jaccard(ensembles[a], ensembles[b])) >= seuil]


def a_ecarter(textes, dates, seuil):
    """Le plus récent gagne. À date égale, le nom le plus court. Un document écarté n'en écarte pas d'autres."""
    gardes = []
    for nom in sorted(sorted(textes, key=lambda n: (len(n), n)), key=lambda n: dates[n], reverse=True):
        if all(jaccard(bardeaux(textes[nom]), bardeaux(textes[g])) < seuil for g in gardes):
            gardes.append(nom)
    return sorted(set(textes) - set(gardes))


if __name__ == "__main__":
    textes = {f.name: f.read_bytes().decode("utf-8", "replace") for d in ("propres", "imparfaits")
              for f in (DONNEES / d).glob("*.md") if f.stat().st_size}
    for seuil in (0.9, 0.7, 0.3):
        print(f"seuil {seuil}")
        for a, b, ressemblance in paires(textes, seuil):
            print(f"  {a:<26}{b:<26}{ressemblance:.2f}")
    print("\nL'effet de la taille des bardeaux, entre acces-vpn.md et astreinte.md, deux sujets différents :")
    for taille in (1, 2, 5):
        print(f"  {taille} mot(s) : {jaccard(*(bardeaux(textes[n], taille) for n in ('acces-vpn.md', 'astreinte.md'))):.2f}")
