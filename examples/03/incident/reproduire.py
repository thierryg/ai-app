"""Joue les mêmes tests sur « le poste » et sur « le serveur ». --ajouter X donne au serveur un élément du poste."""
import argparse
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

ICI = pathlib.Path(__file__).parent
POSTE = {"TZ": "Europe/Paris", "EQUIPE": "plateforme", "cas-local.json": '[{"jetons": 100}, {"jetons": 200}]'}


def jouer(version, elements):
    with tempfile.TemporaryDirectory() as dossier:
        shutil.copytree(ICI / version, dossier, dirs_exist_ok=True)
        env = {"PATH": os.environ["PATH"], "TZ": "UTC", "PYTHONDONTWRITEBYTECODE": "1"}
        for nom, valeur in elements.items():
            if nom.endswith(".json"):
                pathlib.Path(dossier, nom).write_text(valeur)   # Présent sur le poste, jamais ajouté à Git.
            else:
                env[nom] = valeur
        return subprocess.run([sys.executable, "-m", "unittest"], cwd=dossier, env=env, capture_output=True, text=True).stderr


def resumer(sortie):
    echecs = re.findall(r"^(?:FAIL|ERROR): (\w+)", sortie, re.M)
    messages = re.findall(r"^(\w*Error: .*)$", sortie, re.M)
    return [f"{nom} : {message}" for nom, message in zip(echecs, messages, strict=True)]


if __name__ == "__main__":
    analyseur = argparse.ArgumentParser(description=__doc__)
    analyseur.add_argument("--version", default="projet", choices=("projet", "corrige"))
    analyseur.add_argument("--ajouter", action="append", default=[], choices=tuple(POSTE))
    options = analyseur.parse_args()
    for nom, elements in (("poste", POSTE), ("serveur", {c: POSTE[c] for c in options.ajouter})):
        echecs = resumer(jouer(options.version, elements))
        print(f"{nom:<8}: {3 - len(echecs)} test(s) réussi(s) sur 3")
        for echec in echecs:
            print("   ", echec)
