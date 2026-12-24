"""Les cinq écarts : trois de forme, trouvés par l'outil ; deux de fond, trouvés en lisant."""
import csv
import datetime
import pathlib
import statistics
import sys

ICI = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(ICI.parent / "outil"))
import controler  # noqa: E402


def controle_humain(chemin):
    """Le contrôle est-il réel ? Combien de temps, et combien de désaccords ?"""
    with open(chemin, encoding="utf-8") as f:
        lignes = list(csv.DictReader(f))
    return len(lignes), statistics.median(int(l["lecture_s"]) for l in lignes), sum(l["decision"] != l["proposition"] for l in lignes)


if __name__ == "__main__":
    print("FORME, trouvés par l'outil")
    for nom, faute in controler.controler(ICI, datetime.date(2026, 12, 25))[0]:
        print(f"  {nom} : {faute}")
    total, duree, desaccords = controle_humain(ICI / "decisions.csv")
    print("FOND, trouvés en lisant")
    print("  Aide à la lecture des candidatures : noter et classer des candidats, c'est l'annexe III, point 4. Haut risque, pas « transparence »")
    print(f"  Contrôle humain : {total} décisions, {duree:.0f} s de lecture en médiane, {desaccords} désaccord. Personne ne contrôle")
