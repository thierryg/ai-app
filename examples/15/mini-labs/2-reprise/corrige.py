"""Enregistrer et restaurer un point de reprise, dans un simple fichier JSON."""
import json
import os
import pathlib


def enregistrer(chemin, etat):
    provisoire = f"{chemin}.nouveau"
    with open(provisoire, "w", encoding="utf-8") as f:
        json.dump(etat, f, ensure_ascii=False)
        f.flush()
        os.fsync(f.fileno())                                     # Sinon, le système garde le texte en mémoire vive.
    os.replace(provisoire, chemin)                               # Un renommage est fait en entier, ou pas du tout.


def restaurer(chemin):
    fichier = pathlib.Path(chemin)
    return json.loads(fichier.read_text(encoding="utf-8")) if fichier.exists() else {"faites": [], "en_cours": None}


def conduire(chemin, etapes, agir):
    etat = restaurer(chemin)
    for nom in etapes:
        if nom in etat["faites"]:
            continue
        etat["en_cours"] = nom
        enregistrer(chemin, etat)
        agir(nom, f"{pathlib.Path(chemin).stem}/{nom}")
        etat["faites"].append(nom)
        etat["en_cours"] = None
        enregistrer(chemin, etat)
    return etat
