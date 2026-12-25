"""La nouvelle version peut-elle remplacer l'ancienne ?

    python3 barriere.py ANCIENNE NOUVELLE      code 0 : oui ; 1 : non, avec les raisons

Les cas critiques n'admettent aucune régression. Les autres se comptent. Le coût a son plafond.
"""
import json
import sys

from commun import ESPACE

CRITIQUES = {"q01", "q04", "q18"}                                  # Mot de passe, retour arrière, silence d'alerte.
PERTES, SURCOUT = 1, 1.25


def raisons(a, b):
    if a["notes"].keys() != b["notes"].keys():
        return ["les deux versions n'ont pas passé le même examen"]
    perdus = [c for c in a["notes"] if a["notes"][c] and not b["notes"][c]]
    gagnes = [c for c in a["notes"] if b["notes"][c] and not a["notes"][c]]
    r = [f"cas critique perdu : {c}" for c in perdus if c in CRITIQUES]
    if len(perdus) > len(gagnes) + PERTES:
        r.append(f"{len(perdus)} cas perdus, {len(gagnes)} gagnés : " + ", ".join(perdus))
    if b["pannes"]:
        r.append(f"{b['pannes']} pannes pendant l'examen : à refaire")
    if b["jetons"] > a["jetons"] * SURCOUT:
        r.append(f"{b['jetons'] / a['jetons']:.2f} fois plus de jetons")
    return r


if __name__ == "__main__":
    try:
        a, b = [json.loads((ESPACE / "evaluations" / f"{v}.json").read_text(encoding="utf-8")) for v in sys.argv[1:3]]
    except FileNotFoundError as e:
        sys.exit(f"évaluation manquante : {e.filename}")
    refus = raisons(a, b)
    print(f"{a['justes']} → {b['justes']} justes sur {b['cas']}, jetons × {b['jetons'] / a['jetons']:.2f}")
    print("refusée :\n   " + "\n   ".join(refus) if refus else "autorisée")
    sys.exit(bool(refus))
