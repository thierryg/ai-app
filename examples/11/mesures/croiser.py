"""Les sept solutions donnent-elles les mêmes réponses, et le vrai Qdrant les mêmes que la recherche exacte ?

À lancer dans l'image des langages, avec QDRANT_URL et QDRANT_API_KEY. Compile chaque solution, puis compare.
"""
import json
import os
import pathlib
import shlex
import struct
import subprocess

ICI = pathlib.Path(__file__).resolve().parent.parent
questions = [json.loads(l) for l in (ICI / "donnees/questions.jsonl").read_text("utf-8").splitlines()]
brut = (ICI / "donnees/questions.f32").read_bytes()
requetes = []
for i, q in enumerate(questions):
    vecteur = list(struct.unpack_from("<1024f", brut, 4096 * i))
    requetes += [{"mode": m, "question": q["question"], "vecteur": vecteur} for m in ("exacte", "bm25", "hybride", "qdrant")]
entree = "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in requetes)
reference = None
for dossier in sorted((ICI / "solution").iterdir()):
    if not dossier.is_dir():
        continue
    subprocess.run(["make", "-s", "construire"], cwd=dossier, check=True)
    commande = [*shlex.split(subprocess.run(["make", "-s", "commande"], cwd=dossier, check=True, capture_output=True, text=True).stdout), str(ICI / "donnees")]
    env = os.environ | {"COLLECTION": "atelier-" + dossier.name}
    subprocess.run([*commande, "indexer"], cwd=dossier, env=env, check=True, capture_output=True)
    sortie = subprocess.run(commande, cwd=dossier, env=env, input=entree, check=True, capture_output=True, text=True).stdout
    listes = [[r["id"] for r in json.loads(l)["resultats"]] for l in sortie.splitlines()]
    reference = reference or listes
    print(f"{dossier.name:<9} identique à la première : {listes == reference}   Qdrant = exacte : {sum(a == b for a, b in zip(listes[::4], listes[3::4]))} sur 60")
