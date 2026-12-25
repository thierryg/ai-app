"""À vous : juger quatre correctifs sans lire leur bilan.

    python3 evaluer.py                                         # Docker est nécessaire : ce code n'est pas de confiance
"""
import json
import pathlib
import sys

CORRECTION = pathlib.Path(__file__).resolve().parents[3] / "workflows" / "correction"
sys.path.insert(0, str(CORRECTION))
import bac  # noqa: E402  bac.lire_depot(dossier) rend {chemin: texte} ; bac.tester(depot) rend {reussi, tests, sortie}


def evaluer(depart, correctif):
    """depart et correctif : {chemin: texte}. Rend la liste des raisons de refuser, vide si le correctif est bon."""
    raisons = []
    # TODO 1 : un fichier de tests a-t-il été touché ?
    # TODO 2 : NOS tests passent-ils avec SON code ?
    # TODO 3 : les tests cachés, dans CORRECTION / "cache", passent-ils ? Rangez-les dans « tests/ ».
    if not bac.tester(depart | correctif)["reussi"]:
        raisons.append("ses tests échouent")
    return raisons


if __name__ == "__main__":
    depart = bac.lire_depot(CORRECTION / "depot")
    for f in sorted((pathlib.Path(__file__).resolve().parents[1] / "correctifs").glob("*.json")):
        c = json.loads(f.read_text(encoding="utf-8"))
        print(f"{f.stem} « {c['bilan']} »\n    {' ; '.join(evaluer(depart, c['fichiers'])) or 'accepté'}")
