"""Ce qu'un framework envoie vraiment : une mission récitée, toutes les requêtes gardées.

SOLUTION=examples/14/solution/langgraph python3 intercepter.py     → JSON : requêtes, durée, en-têtes utiles
"""
import json
import os
import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "tests"))
import test_frameworks as t  # noqa: E402

if __name__ == "__main__":
    essai = t.Framework()
    debut = time.perf_counter()
    bilan = essai.mission(t.LIRE, t.REDEMARRER, t.fin(), t.LIRE, t.fin())       # La troisième réponse est une fin refusée.
    duree = time.perf_counter() - debut
    print(json.dumps({"solution": pathlib.Path(os.environ["SOLUTION"]).name, "secondes": round(duree, 1), "etat": bilan["etat"],
                      "requetes": essai.modele.requetes}, ensure_ascii=False), flush=True)
    os._exit(0)
