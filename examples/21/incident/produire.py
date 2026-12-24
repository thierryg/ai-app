"""Fabrique les données de l'incident. Elles sont inventées : 200 cas d'évaluation, une semaine de production, 20 exemples de consigne."""
import json
import pathlib
import random

ICI = pathlib.Path(__file__).resolve().parent
alea = random.Random(2026)
# segment : (cas dans le jeu, réussites v1, réussites v2, part du trafic, satisfaits v1, satisfaits v2)
SEGMENTS = {"une information": (140, 117, 135, 0.35, 0.86, 0.89), "plusieurs informations": (40, 26, 29, 0.20, 0.68, 0.71),
            "suite de conversation": (20, 15, 8, 0.45, 0.78, 0.41)}


def ecrire(nom, lignes):
    (ICI / nom).write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in lignes), "utf-8")


cas = []
for segment, (n, bons1, bons2, *_) in SEGMENTS.items():
    v1, v2 = [1] * bons1 + [0] * (n - bons1), [1] * bons2 + [0] * (n - bons2)
    alea.shuffle(v1)
    alea.shuffle(v2)
    cas += [{"id": f"{segment.split()[0]}-{i + 1:03}", "segment": segment, "v1": a, "v2": b} for i, (a, b) in enumerate(zip(v1, v2))]
# Vingt cas que la v1 ratait ont servi d'exemples à la consigne v2 : elle les réussit, évidemment.
fuites = [c for c in cas if c["segment"] == "une information" and not c["v1"]][:20]
rendre = [c for c in cas if c["segment"] == "une information" and c["v1"] and c["v2"]]
for c in fuites:
    if not c["v2"]:
        c["v2"], rendre.pop(0)["v2"] = 1, 0
ecrire("evaluation.jsonl", cas)
ecrire("exemples-v2.jsonl", [{"id_du_cas": c["id"], "role": "exemple dans la consigne v2"} for c in fuites])
trafic = []
for jour in range(1, 15):
    version = "v1" if jour <= 7 else "v2"
    for _ in range(100):
        segment = alea.choices(list(SEGMENTS), [s[3] for s in SEGMENTS.values()])[0]
        trafic.append({"jour": jour, "version": version, "segment": segment, "satisfait": int(alea.random() < SEGMENTS[segment][4 if version == "v1" else 5])})
ecrire("trafic.jsonl", trafic)
