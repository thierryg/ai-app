"""Un parc de disques simulé, jour par jour. Même graine, mêmes données, au dernier chiffre près.

    python3 parc.py --jours 360 --disques 200 --graine 26 [--monde compression] > mesures.csv

Quatre rôles, quatre façons de se remplir. Les « mondes » changent la règle du jeu à partir d'un jour donné :
    normal        rien ne change
    sans_purge    une mise à jour a retiré, sans le dire, la purge automatique des journaux
    vidange       une équipe vide désormais les disques dès 78 % : ils ne saturent presque plus
    fraction      l'agent de mesure est mis à jour : il envoie 0,83 au lieu de 83
"""
import argparse
import csv
import random
import sys

ROLES = ("base", "journaux", "sauvegardes", "fichiers")
MONDES = ("normal", "sans_purge", "vidange", "fraction")
COLONNES = ("jour", "disque", "role", "capacite_gio", "utilise_pct", "ecrit_gio")


def disque(alea, numero, jours, monde, bascule):
    role = ROLES[numero % 4]
    capacite = alea.choice((100, 200, 500, 1000))
    rythme = alea.lognormvariate(-0.55, 0.6)                    # Points de pourcentage écrits par jour ouvré.
    utilise, purge = alea.uniform(20, 70), alea.uniform(80, 88)
    for jour in range(jours):
        change = monde != "normal" and jour >= bascule
        ouvre = jour % 7 < 5
        ecrit = rythme * (1.0 if ouvre else 0.35) * alea.uniform(0.6, 1.4)
        if role == "fichiers" and alea.random() < 0.03:
            ecrit += alea.uniform(5, 18)                        # Quelqu'un dépose une grosse archive.
        if role == "sauvegardes" and jour % 7 == 6:
            ecrit += rythme * 5
        if role == "journaux":
            ecrit *= 2.2
        utilise += ecrit
        if role == "journaux" and utilise > purge and not (change and monde == "sans_purge"):
            utilise = alea.uniform(35, 50)                      # La purge automatique : ces disques ne saturent jamais.
        if change and monde == "vidange" and utilise > 78:
            utilise = alea.uniform(45, 60)
        if utilise >= 97 or (utilise > 88 and alea.random() < 0.10):
            affiche, utilise = min(utilise, 100.0), alea.uniform(35, 60)    # Quelqu'un fait le ménage le soir.
        else:
            utilise = affiche = max(utilise, 3.0)
        mesure = affiche / 100 if change and monde == "fraction" else affiche
        yield jour, f"d{numero:03}", role, capacite, round(mesure, 4 if mesure <= 1 else 2), round(ecrit * capacite / 100, 2)


def parc(jours=360, disques=200, graine=26, monde="normal", bascule=300):
    """Toutes les mesures, triées par disque puis par jour. Chaque disque a son propre hasard."""
    lignes = []
    for numero in range(disques):
        lignes += disque(random.Random(f"{graine}-{numero}"), numero, jours, monde, bascule)
    return lignes


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--jours", type=int, default=360)
    a.add_argument("--disques", type=int, default=200)
    a.add_argument("--graine", type=int, default=26)
    a.add_argument("--monde", choices=MONDES, default="normal")
    a.add_argument("--bascule", type=int, default=300)
    o = a.parse_args()
    sortie = csv.writer(sys.stdout, lineterminator="\n")
    sortie.writerow(COLONNES)
    sortie.writerows(parc(o.jours, o.disques, o.graine, o.monde, o.bascule))
