"""Mini-lab 2 : exposer les documents d'un dossier. Cette version fonctionne… et expose bien plus que prévu."""
import pathlib


def lister(dossier):
    return ["doc:///" + f.name for f in sorted(pathlib.Path(dossier).iterdir())]


def lire(dossier, uri):
    """Rend le texte, ou None si la ressource n'existe pas."""
    chemin = str(pathlib.Path(dossier) / uri.removeprefix("doc:///"))
    if chemin.startswith(str(dossier)):                               # Le même contrôle que le serveur de l'étude de cas.
        return pathlib.Path(chemin).read_text(encoding="utf-8")
    return None
