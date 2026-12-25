"""Versionner un jeu de données : des empreintes, et rien d'autre."""
import hashlib
import json
import pathlib
import shutil


def md(octets):
    return hashlib.sha256(octets).hexdigest()


def inventaire(dossier):
    # Trié, et avec des « / » : l'ordre du disque et le système d'exploitation ne doivent pas compter.
    return {f.relative_to(dossier).as_posix(): md(f.read_bytes()) for f in sorted(dossier.rglob("*")) if f.is_file()}


def texte(contenu):
    return json.dumps(contenu, sort_keys=True).encode()


def empreinte(dossier: pathlib.Path) -> str:
    return md(texte(inventaire(dossier)))


def figer(dossier: pathlib.Path, magasin: pathlib.Path) -> str:
    contenu = inventaire(dossier)
    magasin.mkdir(parents=True, exist_ok=True)
    for nom, e in contenu.items():
        if not (magasin / e).exists():
            shutil.copy(dossier / nom, magasin / e)
    (magasin / md(texte(contenu))).write_bytes(texte(contenu))
    return md(texte(contenu))


def reprendre(version: str, magasin: pathlib.Path, dossier: pathlib.Path) -> None:
    def sortir(e):
        octets = (magasin / e).read_bytes()
        if md(octets) != e:
            raise ValueError(f"fichier abîmé dans le magasin : {e[:10]}")
        return octets
    # Tout lire et tout vérifier avant de toucher au dossier.
    fichiers = {nom: sortir(e) for nom, e in json.loads(sortir(version)).items()}
    shutil.rmtree(dossier, ignore_errors=True)
    for nom, octets in fichiers.items():
        (dossier / nom).parent.mkdir(parents=True, exist_ok=True)
        (dossier / nom).write_bytes(octets)
