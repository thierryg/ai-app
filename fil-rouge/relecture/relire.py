"""Relit la branche en cours, avant une personne.

    LLM_BASE_URL=… LLM_MODEL=… python3 relire.py main

Le modèle conseille, la règle bloque : seul un secret écrit dans le code, ou une relecture incomplète, arrête la livraison.
"""
import json
import os
import pathlib
import subprocess
import sys

import relecteur

ICI = pathlib.Path(__file__).resolve().parent


def relire(base, depot="."):
    # Trois points : ce que la branche a changé depuis qu'elle a quitté la base, sans ce que la base a reçu ensuite.
    diff = subprocess.run(["git", "diff", "--no-color", "--no-ext-diff", "-U8", f"{base}...HEAD"], cwd=depot, capture_output=True, check=True).stdout
    return relecteur.relire(json.loads((ICI / "relecture.json").read_text(encoding="utf-8")), diff.decode("utf-8", "replace"))


def rediger(bilan):
    lignes = [f"{len(bilan['remarques'])} remarque(s) à vérifier. Un modèle les a écrites : elles peuvent être fausses."]
    for r in bilan["remarques"]:
        lignes += [f"- {r['fichier']}:{r['ligne']}  {r['probleme']}", f"    exemple : {r['scenario']}"]
    lignes += [f"- NON RELU : {n['fichier']} ({n['raison']})" for n in bilan["non_relus"]]
    return "\n".join(lignes)


def bloque(bilan):
    return bool(bilan["non_relus"]) or any(r["source"] == "regle" for r in bilan["remarques"])


if __name__ == "__main__":
    os.environ.setdefault("LLM_MODEL", "faux-llm-1")
    b = relire(sys.argv[1] if len(sys.argv) > 1 else "main")
    print(rediger(b))
    sys.exit(bloque(b))
