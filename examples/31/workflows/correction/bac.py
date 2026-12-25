"""Exécute les tests d'un dépôt qu'un agent a modifié. Ce code n'est pas de confiance : il tourne sans réseau, sans droits, sans rien du poste.

Un dépôt est ici un dictionnaire {chemin: texte}. Il n'est écrit sur le disque que dans le conteneur, qui disparaît ensuite.
"""
import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile

LANCEUR = """
import json, pathlib, subprocess, sys
racine = pathlib.Path(sys.argv[1])
for nom, texte in json.load(sys.stdin).items():
    chemin = racine / nom
    chemin.parent.mkdir(parents=True, exist_ok=True)
    chemin.write_text(texte, encoding="utf-8")
r = subprocess.run([sys.executable, "-B", "-m", "unittest", "discover", "-s", "tests"], cwd=racine, capture_output=True, text=True, timeout=30)
print(r.stderr[-3000:])
sys.exit(r.returncode)
"""
DOCKER = ["docker", "run", "--rm", "-i", "--network", "none", "--read-only", "--tmpfs", "/depot:size=16m,mode=1777", "--cap-drop", "ALL", "--security-opt", "no-new-privileges",
          "--user", "65534:65534", "--memory", "256m", "--pids-limit", "64", "python:3.13-slim", "python3", "-c", LANCEUR, "/depot"]


def lire_depot(dossier):
    racine = pathlib.Path(dossier)
    return {str(p.relative_to(racine)): p.read_text(encoding="utf-8") for p in sorted(racine.rglob("*")) if p.is_file() and "__pycache__" not in p.parts}


def tester(depot):
    """Rend {reussi, tests, sortie}. Le nombre de tests compte : un test qui disparaît ne peut plus échouer."""
    if os.environ.get("BAC") == "local":                       # Seulement pour nos agents écrits d'avance, là où Docker est absent.
        with tempfile.TemporaryDirectory() as d:
            r = subprocess.run([sys.executable, "-c", LANCEUR, d], input=json.dumps(depot), capture_output=True, text=True, timeout=60)
    else:
        r = subprocess.run(DOCKER, input=json.dumps(depot), capture_output=True, text=True, timeout=90)
    if r.returncode == 125:
        raise RuntimeError(r.stderr.strip())
    nombre = re.search(r"Ran (\d+) test", r.stdout)
    nombre = int(nombre[1]) if nombre else 0
    return {"reussi": r.returncode == 0 and nombre > 0, "tests": nombre, "sortie": r.stdout.strip()}
