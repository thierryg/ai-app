"""Exécution d'une commande dans une image du cursus.

Le dépôt est envoyé au conteneur par une archive tar, puis les résultats sont rapatriés
de la même façon. Aucun montage : cela fonctionne aussi quand Docker ne peut pas lire
le dossier du projet (SSHFS, démon distant).
"""
import io
import os
import pathlib
import subprocess
import sys
import tarfile

RACINE = pathlib.Path(__file__).resolve().parent.parent
IMAGES = {"documentation": "cursus-ia/documentation:1", "langages": "cursus-ia/langages:1", "ia": "cursus-ia/ia:1",
          "extraction": "cursus-ia/extraction:1", "agents": "cursus-ia/agents:1", "durable": "cursus-ia/durable:1",
          "evaluation": "cursus-ia/evaluation:1", "mlops": "cursus-ia/mlops:1",
          "adaptation": "cursus-ia/adaptation:1", "navigateur": "cursus-ia/navigateur:1", "voix": "cursus-ia/voix:1"}
EXCLUS = {".git", ".claude", "output", "__pycache__", "node_modules", "target", ".venv"}


def dans_conteneur(nom):
    return os.environ.get("CURSUS_CONTENEUR") == nom


def archive():
    tampon = io.BytesIO()
    with tarfile.open(fileobj=tampon, mode="w") as tar:
        def filtre(info):
            parties = pathlib.PurePath(info.name).parts
            # Les secrets locaux n'entrent jamais dans un conteneur de construction.
            return None if EXCLUS & set(parties) or parties[-1:] == (".env",) else info
        for element in sorted(RACINE.iterdir()):
            tar.add(element, element.name, filter=filtre)
    return tampon.getvalue()


def executer(nom, commande, resultats=(), reseau=False):
    """Lance la commande et rapatrie les dossiers ou fichiers « resultats ». Renvoie le code de sortie."""
    image = IMAGES[nom]
    if subprocess.run(["docker", "image", "inspect", image], capture_output=True).returncode:
        sys.exit(f"Image {image} absente. Lancez d'abord : make images")
    script = ('tar -xf - && { "$@" >&2; code=$?; } ; '
              + (f"mkdir -p {' '.join(r for r in resultats if not pathlib.Path(r).suffix) or '.'} && tar -cf - {' '.join(resultats)} ; " if resultats else "")
              + "exit $code")
    options = ["docker", "run", "--rm", "-i", "--user", f"{os.getuid()}:{os.getgid()}",
               "--cap-drop=ALL", "--security-opt=no-new-privileges",
               "--tmpfs", "/work:exec,mode=1777"]
    if not reseau:
        options.append("--network=none")
    retour = subprocess.run(options + [image, "sh", "-c", script, "sh", *commande],
                            input=archive(), stdout=subprocess.PIPE)
    if resultats and retour.stdout:
        with tarfile.open(fileobj=io.BytesIO(retour.stdout)) as tar:
            tar.extractall(RACINE, filter="data")
    return retour.returncode


if __name__ == "__main__":
    if len(sys.argv) < 3 or sys.argv[1] not in IMAGES:
        sys.exit("Usage : conteneur.py documentation|langages|ia|extraction|agents|durable|evaluation|mlops|adaptation|navigateur|voix commande [arguments]")
    sys.exit(executer(sys.argv[1], sys.argv[2:]))
