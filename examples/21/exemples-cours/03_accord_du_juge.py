"""Le juge et l'humain sont-ils d'accord ? Le taux d'accord flatte, le kappa corrige. Mesures réelles, Qwen3.5 4B."""
import json
import pathlib

DONNEES = pathlib.Path(__file__).resolve().parents[1] / "donnees/juge-4b.jsonl"
notes = [n for n in map(json.loads, DONNEES.read_text("utf-8").splitlines()) if n["essai"] == "seule"]


def kappa(paires):
    n = len(paires)
    accord = sum(h == j for h, j in paires) / n
    humain, juge = sum(h for h, _ in paires) / n, sum(j for _, j in paires) / n
    hasard = humain * juge + (1 - humain) * (1 - juge)       # Deux personnes qui répondraient sans lire.
    return accord, hasard, (accord - hasard) / (1 - hasard)


def montrer(nom, paires):
    accord, hasard, k = kappa(paires)
    print(f"{nom:<34} accord {accord:.0%}   dû au hasard {hasard:.0%}   kappa {k:.2f}")


for avec in (False, True):
    montrer("juge " + ("avec les extraits" if avec else "sans référence"),
            [(n["juste"], n["verdict"] == "oui") for n in notes if n["avec_reference"] == avec])
montrer("un tampon qui dit toujours « oui »", [(True, True)] * 90 + [(False, True)] * 10)
