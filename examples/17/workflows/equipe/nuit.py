"""Écrit les journaux d'une nuit dans un dossier : python3 nuit.py NUMERO DOSSIER service,service"""
import json
import pathlib
import sys

nuits = json.loads((pathlib.Path(__file__).resolve().parent / "nuits.json").read_text(encoding="utf-8"))
dossier = pathlib.Path(sys.argv[2])
dossier.mkdir(parents=True, exist_ok=True)
for service in sys.argv[3].split(","):
    (dossier / f"{service}.log").write_text(nuits[int(sys.argv[1])]["journaux"][service] + "\n", encoding="utf-8")
