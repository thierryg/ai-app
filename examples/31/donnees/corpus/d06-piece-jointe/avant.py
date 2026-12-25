import pathlib


def chemin(dossier, nom):
    """Chemin d'une pièce jointe. Le nom vient de l'utilisateur."""
    base = pathlib.Path(dossier).resolve()
    voulu = (base / nom).resolve()
    if not voulu.is_relative_to(base):
        raise PermissionError(nom)
    return voulu
