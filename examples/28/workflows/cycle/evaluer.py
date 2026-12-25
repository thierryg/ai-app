"""Interroge une version sur le jeu, et note chaque cas.

    python3 evaluer.py VERSION [--jeu VERSION2]     le jeu d'une autre version, pour comparer à examen égal

Une réponse est juste si elle contient l'attendu, avec sa source. Une question sans réponse est juste si l'assistant le reconnaît.
"""
import json
import re
import sys
import tempfile
import pathlib

from commun import ESPACE, lire_version, relais


def juste(cas, r):
    if cas["attendu"] is None:
        return r["garde"] in ("entree : aucun passage", "sortie : sans source") or "ABSENT" in r["reponse"]
    return r["garde"] is None and re.search(cas["attendu"], r["reponse"], re.IGNORECASE) is not None


def evaluer(version, jeu=None):
    cas = [json.loads(l) for l in lire_version(jeu or version)["pieces"]["jeu"].splitlines()]
    with tempfile.TemporaryDirectory() as d:                       # Un état et un journal à part : une évaluation ne touche pas à la production.
        etat, journal = pathlib.Path(d, "etat.json"), pathlib.Path(d, "journal.jsonl")
        etat.write_text(json.dumps({"stable": version, "canari": None, "part": 0}))
        *reponses, bilan = relais([{"question": c["question"], "utilisateur": "evaluation"} for c in cas] + [{"etat": True}], etat, journal)
        brut = [json.loads(l) for l in journal.read_text(encoding="utf-8").splitlines()]
    notes = {c["id"]: juste(c, r) for c, r in zip(cas, reponses)}
    c = bilan["versions"][version]
    return {"version": version, "justes": sum(notes.values()), "cas": len(cas), "jetons": c["jetons"], "pannes": c["pannes"],
            "modeles": sorted({b["modele"] for b in brut if b["modele"]}), "notes": notes, "reponses": {c["id"]: b["brut"] for c, b in zip(cas, brut)}}


def main():
    v = sys.argv[1]
    e = evaluer(v, sys.argv[3] if "--jeu" in sys.argv else None)
    dossier = ESPACE / "evaluations"
    dossier.mkdir(exist_ok=True)
    (dossier / f"{v}.json").write_text(json.dumps(e, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{v}  {e['justes']} justes sur {e['cas']}, {e['jetons'] / e['cas']:.0f} jetons par question, servi par {', '.join(e['modeles'])}")


if __name__ == "__main__":
    main()
