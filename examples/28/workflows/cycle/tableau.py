"""Ce que l'on regarde chaque matin, par version : volume, refus, coût, modèle servi.

    python3 tableau.py [prix du million de jetons, en euros]
"""
import collections
import json
import sys

from commun import ESPACE


def main():
    prix = float(sys.argv[1]) if len(sys.argv) > 1 else 0.5        # Un prix d'exemple. Mettez le vôtre.
    par = collections.defaultdict(list)
    for l in (ESPACE / "journal.jsonl").read_text(encoding="utf-8").splitlines():
        e = json.loads(l)
        par[e["version"]].append(e)
    print(f"{'version':13} questions  sans source  entrée  pannes  jetons  € / 1000  modèle servi")
    for v, t in par.items():
        g = collections.Counter((e["garde"] or "").split(" : ")[0] for e in t)
        jetons = sum(e["jetons"] for e in t) / len(t)
        print(f"{v:13} {len(t):9} {g['sortie'] / len(t):12.1%} {g['entree']:7} {g['panne']:7} {jetons:7.0f} {jetons * prix / 1000:9.2f}  {', '.join(sorted({e['modele'] for e in t if e['modele']}))}")


if __name__ == "__main__":
    main()
