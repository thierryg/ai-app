"""Ranger le catalogue par couche, puis décomposer une phrase courante du marché."""
import collections
import json
import pathlib

CATALOGUE = pathlib.Path(__file__).parents[1] / "donnees/catalogue.json"
COUCHES = ("fournisseur", "plateforme", "agent", "infrastructure")


def par_couche(fiches):
    groupes = collections.defaultdict(list)
    for fiche in fiches:
        groupes[fiche["couche"]].append(fiche["nom"])
    return groupes


def editeurs_multiples(fiches):
    """Éditeurs présents dans plusieurs couches : ceux dont le nom seul est ambigu."""
    couches = collections.defaultdict(set)
    for fiche in fiches:
        if fiche["editeur"]:
            couches[fiche["editeur"]].add(fiche["couche"])
    return {editeur: sorted(c) for editeur, c in sorted(couches.items()) if len(c) > 1}


if __name__ == "__main__":
    fiches = json.loads(CATALOGUE.read_text())
    groupes = par_couche(fiches)
    for couche in COUCHES:
        print(f"{couche:<15}{len(groupes[couche]):>4}  {', '.join(groupes[couche][:4])}…")
    print("\nUn éditeur, plusieurs couches :")
    for editeur, couches in editeurs_multiples(fiches).items():
        print(f"  {editeur:<22}{', '.join(couches)}")
