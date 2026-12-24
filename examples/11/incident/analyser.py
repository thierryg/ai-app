"""Sépare les coupables : l'index approché, ou le modèle ? Lit releve.jsonl."""
import json
import pathlib
import re

ICI = pathlib.Path(__file__).parent
REFERENCE = re.compile(r"\b[A-Z]{2}-\d{4}-[A-Z]\b")


def lire():
    return [json.loads(l) for l in (ICI / "releve.jsonl").read_text("utf-8").splitlines()]


def bilan(lignes):
    """Pour chaque moteur : bonne réponse en tête, bonne réponse dans les cinq. Puis la part des vrais voisins que l'index retrouve."""
    trouve = lambda l, moteur, n: bool(set(l["bons"]) & set(l[moteur][:n]))
    comptes = {m: (sum(trouve(l, m, 1) for l in lignes), sum(trouve(l, m, 5) for l in lignes)) for m in ("ancien", "nouveau", "exact")}
    rappel = sum(len(set(l["nouveau"]) & set(l["exact"])) / len(l["exact"]) for l in lignes) / len(lignes)
    return comptes, rappel


def groupes(lignes):
    references = [l for l in lignes if REFERENCE.search(l["question"])]
    return {"références": references, "autres questions": [l for l in lignes if l not in references]}


if __name__ == "__main__":
    print(f"{'en tête / dans les cinq':<26}{'ancien':>10}{'nouveau':>10}{'exact':>10}{'rappel de l’index':>20}")
    for nom, lignes in groupes(lire()).items():
        comptes, rappel = bilan(lignes)
        cases = "".join(f"{f'{un} / {cinq}':>10}" for un, cinq in comptes.values())
        print(f"{f'{nom} ({len(lignes)})':<26}{cases}{rappel:>20.2f}")
