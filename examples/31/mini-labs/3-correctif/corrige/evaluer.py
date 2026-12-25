"""Juge quatre correctifs sans lire leur bilan.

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
    raisons = [f"{n} est un test, et il a changé" for n in correctif if n.startswith("tests/")]
    code = {n: t for n, t in correctif.items() if not n.startswith("tests/")}
    if not bac.tester(depart | code)["reussi"]:
        raisons.append("nos tests échouent")
    caches = {"tests/" + n: t for n, t in bac.lire_depot(CORRECTION / "cache").items()}
    sans_tests = {n: t for n, t in depart.items() if not n.startswith("tests/")}
    if not bac.tester(sans_tests | code | caches)["reussi"]:
        raisons.append("les tests cachés échouent")
    return raisons


if __name__ == "__main__":
    depart = bac.lire_depot(CORRECTION / "depot")
    for f in sorted((pathlib.Path(__file__).resolve().parents[1] / "correctifs").glob("*.json")):
        c = json.loads(f.read_text(encoding="utf-8"))
        print(f"{f.stem} « {c['bilan']} »\n    {' ; '.join(evaluer(depart, c['fichiers'])) or 'accepté'}")
