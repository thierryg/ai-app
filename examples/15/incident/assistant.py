"""Un assistant qui se souvient de chacun. Il fonctionnait très bien, jusqu'à la démonstration devant douze clients.

python3 assistant.py            un client à la fois, puis douze ensemble ; écrit releve.jsonl
"""
import json
import pathlib
import random
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor

MEMOIRE = {f"client{n:02d}": f"dossier {4800 + n}" for n in range(1, 13)}
alea = random.Random(15)

utilisateur_courant = None                                       # « Pour ne pas le passer partout. »


def lire_souvenir():
    return MEMOIRE[utilisateur_courant]


def modele(demande):
    """Le modèle met un moment à répondre."""
    time.sleep(alea.uniform(0.005, 0.03))
    return demande


def repondre(utilisateur):
    global utilisateur_courant
    utilisateur_courant = utilisateur
    debut = time.perf_counter_ns()
    modele("Reformule la question.")                             # Pendant cette attente, un autre fil d'exécution travaille.
    souvenir, lu = lire_souvenir(), time.perf_counter_ns()
    return {"demandeur": utilisateur, "souvenir_rendu": souvenir, "debut": debut, "lu": lu,
            "fil": threading.current_thread().name.rsplit("_", 1)[-1]}


def relever(ouvriers, demandes=60):
    with ThreadPoolExecutor(ouvriers) as fils:
        lignes = list(fils.map(repondre, [f"client{1 + i % 12:02d}" for i in range(demandes)]))
    origine = min(l["debut"] for l in lignes)
    return [l | {"ouvriers": ouvriers, "debut": (l["debut"] - origine) // 1000, "lu": (l["lu"] - origine) // 1000} for l in lignes]      # En microsecondes.


if __name__ == "__main__":
    pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "releve.jsonl").write_text(
        "".join(json.dumps(l, ensure_ascii=False) + "\n" for o in (1, 12) for l in relever(o)), encoding="utf-8")
