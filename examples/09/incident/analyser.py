"""Compare deux périodes du journal, équipe par équipe. Les coûts sont en microdollars, affichés en dollars."""
import collections
import csv
import pathlib

JOURNAL = pathlib.Path(__file__).resolve().parent / "journal.csv"


def bilan(debut, fin):
    """Par équipe : requêtes, jetons lus, part en cache, jetons écrits par requête, coût."""
    totaux = collections.defaultdict(lambda: [0, 0, 0, 0, 0])
    with open(JOURNAL, encoding="utf-8") as fichier:
        for l in csv.DictReader(fichier):
            if debut <= int(l["jour"]) <= fin:
                for nom in (l["equipe"], "total"):
                    for rang, valeur in enumerate((1, l["entree"], l["cache"], l["sortie"], l["cout"])):
                        totaux[nom][rang] += int(valeur)
    return {nom: {"requetes": n, "cache": c / e, "sortie": s / n, "cout": cout / 1e6} for nom, (n, e, c, s, cout) in totaux.items()}


if __name__ == "__main__":
    avant, apres = bilan(1, 5), bilan(6, 10)
    print("équipe      requêtes         en cache       jetons écrits    coût")
    for nom in avant:
        a, b = avant[nom], apres[nom]
        print(f"{nom:10}  {a['requetes']:4} → {b['requetes']:4}   {a['cache']:4.0%} → {b['cache']:4.0%}   "
              f"{a['sortie']:5.0f} → {b['sortie']:5.0f}   {a['cout']:6.2f} → {b['cout']:6.2f} $")
