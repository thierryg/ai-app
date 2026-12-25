"""Les réponses attendues, calculées par scikit-learn lui-même. Le service, dans tout langage, doit dire pareil.

    À lancer dans l'espace de l'atelier, après « dvc repro » : python3 …/donnees/faire_attendus.py
"""
import json
import pathlib

import skops.io
from prevoir import Refus, lire, variables

ici = pathlib.Path(__file__).parent
original = skops.io.load("sorties/modele.skops", trusted=["sklearn.tree._tree.Tree"])
attendus = []
for ligne in (ici / "demandes.jsonl").read_text(encoding="utf-8").splitlines():
    try:
        _, role, capacite, m = lire(ligne)
        attendus.append(float(original.predict_proba([variables(role, capacite, m)])[0, 1]))
    except Refus as r:
        attendus.append(str(r))
print(json.dumps(attendus, indent=0))
