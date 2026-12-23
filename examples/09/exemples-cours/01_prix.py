"""Le prix d'une requête, à partir de ses compteurs. 1 $ par million de jetons = 1 microdollar par jeton."""
import json
import pathlib

TARIFS = json.loads((pathlib.Path(__file__).resolve().parents[1] / "donnees/tarifs.json").read_text(encoding="utf-8"))["modeles"]


def cout(tarif, entree, sortie, cache=0):
    """En microdollars. « cache » fait partie de « entree »."""
    return (entree - cache) * tarif["entree"] + cache * tarif["cache"] + sortie * tarif["sortie"]


if __name__ == "__main__":
    print("une requête : 3 000 jetons lus, 200 écrits         sans cache   2 500 en cache")
    for nom, tarif in TARIFS.items():
        print(f"{nom:20} pour 1 000 requêtes  {cout(tarif, 3000, 200) / 1000:18.2f} $  {cout(tarif, 3000, 200, 2500) / 1000:12.2f} $")
