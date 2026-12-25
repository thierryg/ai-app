"""Réunit les six pièces de l'assistant en une version scellée.

    python3 sceller.py application "Premier essai"      écrit espace/versions/<nom>.json
"""
import json
import pathlib
import sys

from commun import ESPACE, FICHIERS, differences, ecrire_version, lire_version


def main():
    dossier, message = pathlib.Path(sys.argv[1]), sys.argv[2]
    pieces = {p: (dossier / f).read_text(encoding="utf-8").strip() + ("\n" if f.endswith(".jsonl") else "") for p, f in FICHIERS.items()}
    for p in ("parametres", "gardes"):
        json.loads(pieces[p])                                      # Une pièce illisible se découvre ici, pas en production.
    etat = ESPACE / "etat.json"
    parent = json.loads(etat.read_text(encoding="utf-8"))["stable"] if etat.exists() else None
    v = ecrire_version(pieces, message=message, parent=parent)
    if parent is None:
        etat.write_text(json.dumps({"stable": v, "canari": None, "part": 0}) + "\n", encoding="utf-8")
        print(f"{v}  première version, mise en service")
    elif v == parent:
        print(f"{v}  rien n'a changé")
    else:
        print(f"{v}  change : {', '.join(differences(lire_version(parent), lire_version(v)))}")


if __name__ == "__main__":
    main()
