"""Lit le relevé. Compte les mélanges, et dit qui a « volé » la place de qui."""
import json
import pathlib
import sys

ICI = pathlib.Path(__file__).parent
fichier = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else ICI / "releve.jsonl"
lignes = [json.loads(l) for l in fichier.read_text(encoding="utf-8").splitlines()]
for ouvriers in (1, 12):
    lot = [l for l in lignes if l["ouvriers"] == ouvriers]
    faux = [l for l in lot if int(l["demandeur"][-2:]) + 4800 != int(l["souvenir_rendu"].split()[1])]
    explique = 0
    for l in faux:
        # Hypothèse : le souvenir rendu est celui de la dernière demande COMMENCÉE avant cette lecture.
        dernier = max((x for x in lot if x["debut"] <= l["lu"]), key=lambda x: x["debut"])
        explique += int(dernier["demandeur"][-2:]) + 4800 == int(l["souvenir_rendu"].split()[1])
    print(f"{ouvriers:>2} demande(s) à la fois : {len(faux)} mélanges sur {len(lot)}" + (f", dont {explique} expliqués par la dernière demande commencée" if faux else ""))
    for l in faux[:3]:
        print(f"   {l['demandeur']} reçoit « {l['souvenir_rendu']} », demandé à {l['debut'] / 1000:.1f} ms, lu à {l['lu'] / 1000:.1f} ms")
