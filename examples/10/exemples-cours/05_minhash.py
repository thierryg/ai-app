"""MinHash : estimer la ressemblance de deux textes sans les comparer mot à mot."""
import hashlib
import pathlib
import re

DONNEES = pathlib.Path(__file__).parent.parent / "donnees"


def bardeaux(texte, taille=5):
    mots = re.findall(r"[^\W_]+", texte.lower())
    return {" ".join(mots[i:i + taille]) for i in range(max(1, len(mots) - taille + 1))}


def jaccard(a, b):
    return len(a & b) / len(a | b)


def signature(ensemble, fonctions=128):
    """Pour chaque fonction de hachage, on ne garde que la plus petite valeur. 128 nombres remplacent le texte."""
    return [min(int.from_bytes(hashlib.blake2b(b.encode(), digest_size=8, salt=i.to_bytes(2)).digest()) for b in ensemble)
            for i in range(fonctions)]


def estimer(a, b):
    return sum(x == y for x, y in zip(a, b)) / len(a)


def candidat(ressemblance, bandes, lignes):
    """Probabilité que deux textes partagent au moins une bande entière, donc soient comparés."""
    return 1 - (1 - ressemblance ** lignes) ** bandes


if __name__ == "__main__":
    lire = lambda nom: bardeaux((DONNEES / nom).read_text("utf-8"))
    vpn = lire("propres/acces-vpn.md")
    for nom in ("imparfaits/acces-vpn-ancien.md", "propres/comptes.md"):
        autre = lire(nom)
        print(f"{nom:<34}exacte {jaccard(vpn, autre):.2f}   estimée {estimer(signature(vpn), signature(autre)):.2f}")
    print("\nChance d'être comparés, 128 valeurs découpées en bandes :")
    print("ressemblance    16 × 8    32 × 4")
    for r in (0.3, 0.5, 0.7, 0.8, 0.9):
        print(f"{r:>12.0%}{candidat(r, 16, 8):>10.0%}{candidat(r, 32, 4):>10.0%}")
