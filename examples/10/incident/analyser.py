"""Localise le défaut : on croise le symptôme avec chaque étape inscrite dans le lignage."""
import collections
import json
import pathlib
import re

ABIME = re.compile(r"Ã.|Â.|â€|\ufffd")


def lire():
    chemin = pathlib.Path(__file__).parent / "fragments.jsonl"
    return [json.loads(ligne) for ligne in chemin.read_text("utf-8").splitlines()]


def croiser(fragments, champ):
    """{valeur du champ: (fragments abîmés, total)}"""
    total, abimes = collections.Counter(), collections.Counter()
    for f in fragments:
        total[f[champ]] += 1
        abimes[f[champ]] += bool(ABIME.search(f["texte"]))
    return {valeur: (abimes[valeur], total[valeur]) for valeur in sorted(total)}


if __name__ == "__main__":
    fragments = lire()
    print(f"{sum(bool(ABIME.search(f['texte'])) for f in fragments)} fragments abîmés sur {len(fragments)}")
    for champ in ("extracteur", "chaine"):
        print(champ)
        for valeur, (n, total) in croiser(fragments, champ).items():
            print(f"  {valeur:<8}{n:>4} / {total:<4}{n / total:>5.0%}")
    exemple = next(f["texte"] for f in fragments if ABIME.search(f["texte"]))
    print("lu     :", exemple[:60])
    print("réparé :", exemple.encode("cp1252", "replace").decode("utf-8", "replace")[:60])
