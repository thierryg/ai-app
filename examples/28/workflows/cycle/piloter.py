"""Livre une version par paliers : 10 %, 50 %, puis tout le monde. Le relais l'arrête seul si elle échoue plus que l'ancienne.

    python3 piloter.py VERSION [--sans-barriere]

Les personnes et leurs questions sont simulées. En vrai, elles arrivent toutes seules, et un palier dure des heures.
"""
import json
import random
import sys

from barriere import raisons
from commun import ESPACE, lire_version, relais
from evaluer import juste

PALIERS, PERSONNES, QUESTIONS, MINIMUM = (10, 50), 1000, 1200, 100


def circulation(cas, alea):
    """Des personnes fidèles, des questions tirées du jeu. Un avis sur dix réponses fausses : les gens se plaignent peu."""
    return [(alea.choice(cas), f"personne-{alea.randrange(PERSONNES)}") for _ in range(QUESTIONS)]


def main():
    v, alea = sys.argv[1], random.Random(28)
    etat = json.loads((ESPACE / "etat.json").read_text(encoding="utf-8"))
    if "--sans-barriere" not in sys.argv:
        try:
            a, b = [json.loads((ESPACE / "evaluations" / f"{x}.json").read_text(encoding="utf-8")) for x in (etat["stable"], v)]
        except FileNotFoundError as e:
            sys.exit(f"évaluation manquante : {e.filename}")
        if r := raisons(a, b):
            sys.exit("refusée par la barrière : " + " ; ".join(r))
    cas = [json.loads(l) for l in lire_version(etat["stable"])["pieces"]["jeu"].splitlines()]
    for part in PALIERS:
        trafic = circulation(cas, alea)
        r = relais([{"canari": v, "part": part}] + [{"question": c["question"], "utilisateur": u} for c, u in trafic], MINIMUM=MINIMUM)[1:]
        n = [x["version"] == v for x in r]
        fautes = {c: sum(not juste(k[0], x) for k, x, y in zip(trafic, r, n) if y == c) for c in (True, False)}
        print(f"{part:3} %  nouvelle : {sum(n)} questions, {fautes[True]} fautes    ancienne : {len(n) - sum(n)} questions, {fautes[False]} fautes")
        if arret := next((x["evenement"] for x in r if "evenement" in x), None):
            print(f"       {arret}\n       après {next(i for i, x in enumerate(r, 1) if 'evenement' in x)} questions sur {QUESTIONS}")
            return 1
    relais([{"promouvoir": True}])
    print(f"100 %  {v} est en service, {etat['stable']} reste prête à revenir")
    return 0


if __name__ == "__main__":
    sys.exit(main())
