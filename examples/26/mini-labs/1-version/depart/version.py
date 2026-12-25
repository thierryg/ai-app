"""Versionner un jeu de données. À vous d'écrire les trois fonctions."""
import pathlib


def empreinte(dossier: pathlib.Path) -> str:
    """Une seule chaîne pour tout le dossier. Même contenu et mêmes noms : même empreinte, sur toute machine."""
    return str(dossier.stat().st_mtime)       # Est-ce le contenu ? Copiez le dossier, et regardez.


def figer(dossier: pathlib.Path, magasin: pathlib.Path) -> str:
    """Range le contenu du dossier dans le magasin. Un fichier déjà présent n'est pas rangé deux fois. Rend l'empreinte."""
    raise NotImplementedError


def reprendre(version: str, magasin: pathlib.Path, dossier: pathlib.Path) -> None:
    """Remet le dossier exactement dans l'état de cette version. Un fichier abîmé dans le magasin lève ValueError."""
    raise NotImplementedError
