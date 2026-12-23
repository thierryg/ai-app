"""Vérifier qu'un fichier téléchargé est exactement celui qui a été validé.

Usage : 05_verrou.py verrou.txt        où chaque ligne contient « empreinte  fichier »
"""
import hashlib
import pathlib
import sys


def verifier(verrou):
    """Renvoie la liste des anomalies : une liste vide signifie que tout est conforme."""
    dossier, anomalies = verrou.parent, []
    for ligne in verrou.read_text().splitlines():
        attendue, nom = ligne.split(maxsplit=1)
        fichier = dossier / nom
        if not fichier.exists():
            anomalies.append(f"absent    {nom}")
        elif hashlib.sha256(fichier.read_bytes()).hexdigest() != attendue:
            anomalies.append(f"modifié   {nom}")
    return anomalies


if __name__ == "__main__":
    problemes = verifier(pathlib.Path(sys.argv[1]))
    print("\n".join(problemes) or "conforme")
    sys.exit(1 if problemes else 0)
