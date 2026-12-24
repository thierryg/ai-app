"""Mini-lab 2, corrigé : on ne contrôle plus un chemin, on cherche dans la liste de ce qui est exposé."""
import pathlib


def exposes(dossier):
    return {"doc:///" + f.name: f for f in sorted(pathlib.Path(dossier).glob("*.md")) if f.is_file() and not f.is_symlink()}


def lister(dossier):
    return list(exposes(dossier))


def lire(dossier, uri):
    fichier = exposes(dossier).get(uri)
    return fichier.read_text(encoding="utf-8") if fichier else None
