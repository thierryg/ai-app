import pathlib


def chemin(dossier, nom):
    """Chemin d'une pièce jointe. Le nom vient de l'utilisateur."""
    base = pathlib.Path(dossier).resolve()
    return (base / nom).resolve()
