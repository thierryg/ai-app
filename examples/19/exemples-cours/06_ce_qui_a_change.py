"""Quelqu'un a déplacé trois cases, et changé un seuil. Que montre git, et que faudrait-il montrer ?"""
import copy
import difflib
import json
import pathlib

EXPORT = pathlib.Path(__file__).resolve().parent.parent / "workflows/n8n/documents.json"
DECOR = {"position", "id", "versionId", "meta", "updatedAt", "createdAt"}


def charger():
    brut = json.loads(EXPORT.read_text("utf-8"))
    return brut[0] if isinstance(brut, list) else brut


def modifier(flux):
    flux = copy.deepcopy(flux)
    for noeud in flux["nodes"][:3]:
        noeud["position"] = [noeud["position"][0] + 40, noeud["position"][1] + 25]
    [noeud] = [n for n in flux["nodes"] if ">= 1000" in json.dumps(n["parameters"])]
    noeud["parameters"] = json.loads(json.dumps(noeud["parameters"]).replace(">= 1000", ">= 10000"))
    flux["nodes"].reverse()                                      # L'éditeur n'a jamais promis de garder l'ordre.
    return flux


def lignes_git(a, b):
    return sum(x[0] in "+-" and x[:3] not in ("+++", "---") for x in difflib.unified_diff(*(json.dumps(f, indent=2, ensure_ascii=False).splitlines() for f in (a, b)), lineterm=""))


def comparer(a, b):
    """Nœud par nœud, sans le décor."""
    a, b = ({n["name"]: {c: v for c, v in n.items() if c not in DECOR} for n in f["nodes"]} for f in (a, b))
    for nom in sorted(a.keys() | b.keys()):
        if a.get(nom) != b.get(nom):
            avant, apres = (json.dumps(x.get(nom, {}), ensure_ascii=False).replace("\\n", "\n").splitlines() for x in (a, b))
            yield nom, [x.strip() for x in difflib.unified_diff(avant, apres, lineterm="", n=0) if x[0] in "+-" and x[:3] not in ("+++", "---")]


if __name__ == "__main__":
    avant = charger()
    apres = modifier(avant)
    print("git montre", lignes_git(avant, apres), "lignes modifiées")
    for nom, changements in comparer(avant, apres):
        print("un seul nœud a changé :", nom)
        for c in changements:
            print("  ", c[:110])
