#!/bin/sh
# Rassemble l'atelier dans le dossier courant, vide, et en fait un dépôt Git et DVC. À lancer dans l'image « mlops ».
set -eu
CH=$(cd "$(dirname "$0")/../.." && pwd)
[ -z "$(ls -A)" ] || { echo "ce dossier n'est pas vide" >&2; exit 1; }
cp "$CH"/workflows/pipeline/*.py "$CH"/workflows/pipeline/*.yaml "$CH"/donnees/parc.py "$CH"/donnees/demandes.jsonl "$CH"/solution/python3/prevoir.py .
printf 'mlflow.db\nmlruns/\nservice/\n__pycache__/\nsorties/surveillance.json\nsorties/derive.html\n' > .gitignore
git init -q -b main . && dvc init -q
git add . && git commit -qm "Le pipeline"
echo "prêt : dvc repro"
