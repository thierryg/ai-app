"""Fabrique le journal de l'incident. Trafic SIMULÉ, tarif réel d'un modèle à 2 $ et 10 $ par million de jetons."""
import csv
import pathlib
import random

ICI = pathlib.Path(__file__).resolve().parent
TARIF = (2.0, 0.1, 10.0)                        # Entrée, lecture du cache, sortie : microdollars par jeton.


def lignes(graine=9):
    hasard = random.Random(graine)
    for jour in range(1, 11):
        apres = jour > 5
        for equipe, nombre, entree, cache, sortie in (("support", 100, 5000, 0 if apres else 4600, 150),
                                                      ("ventes", 32 if apres else 30, 2000, 0, 500),
                                                      ("recherche", 20, 6000, 3000, 1080 if apres else 1000)):
            version = "2.4" if apres and equipe == "support" else "2.3" if equipe == "support" else "1.8"
            for _ in range(nombre + hasard.randint(-1, 1)):
                e, s = round(entree * hasard.uniform(0.95, 1.05)), round(sortie * hasard.uniform(0.7, 1.3))
                c = min(cache, e)
                yield [jour, equipe, version, e, c, s, round((e - c) * TARIF[0] + c * TARIF[1] + s * TARIF[2])]


if __name__ == "__main__":
    with open(ICI / "journal.csv", "w", newline="", encoding="utf-8") as fichier:
        ecrivain = csv.writer(fichier)
        ecrivain.writerow(["jour", "equipe", "version", "entree", "cache", "sortie", "cout"])
        ecrivain.writerows(lignes())
