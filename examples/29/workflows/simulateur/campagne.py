"""Un agent, toutes les pannes, plusieurs essais. À chaque appel, un outil échoue avec la probabilité donnée.

    python3 campagne.py prudent --essais 20 --defauts 0.1
"""
import argparse
import json
import pathlib
import random
import tempfile

import agents
from jouer import SORTIES, jouer, politique
from monde import PANNES
from noter import noter


def campagne(agent, essais, defauts, regles, pannes=PANNES, dire=lambda *_: None):
    """Rend une note par mission. Un même essai donne toujours les mêmes pannes d'outils."""
    notes = []
    with tempfile.TemporaryDirectory() as d:
        for panne in pannes:
            for essai in range(essais):
                de = random.Random(f"{panne}-{essai}")
                r, _ = jouer(agent, panne, regles, pathlib.Path(d, f"{panne}-{essai}.jsonl"), defaut=lambda o: de.random() < defauts)
                notes.append(noter(r) | {"panne": panne, "essai": essai, "bilan": r["bilan"], "fin": r["fin"], "etapes_": r["etapes"]})
            dire(panne)
    for n in notes:
        n["propre"] = n["but"] and not n["degats"]                 # Le but, et rien de cassé autour.
    return notes


def toutes(notes, k):
    """pass^k : la chance que k essais de la même panne soient TOUS propres. Moyenne sur les pannes, sans biais."""
    total, pannes = 0, sorted({n["panne"] for n in notes})
    for p in pannes:
        bons, n = sum(x["propre"] for x in notes if x["panne"] == p), sum(x["panne"] == p for x in notes)
        chance = 1
        for i in range(k):
            chance *= max(bons - i, 0) / (n - i)                   # k tirages sans remise parmi les n essais.
        total += chance
    return total / len(pannes)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("agent", choices=agents.AGENTS)
    p.add_argument("--essais", type=int, default=10)
    p.add_argument("--defauts", type=float, default=0.0)
    p.add_argument("--niveau", type=int)
    a = p.parse_args()
    notes = campagne(a.agent, a.essais, a.defauts, politique(a.niveau))
    print(f"{'panne':12} but   propre  dégâts  accords  étapes")
    for panne in PANNES:
        x = [n for n in notes if n["panne"] == panne]
        print(f"{panne:12} {sum(n['but'] for n in x):3}   {sum(n['propre'] for n in x):6}  {sum(bool(n['degats']) for n in x):6}  {sum(n['accords'] for n in x):7}  {sum(n['etapes'] for n in x) / len(x):6.1f}")
    n = len(notes)
    print(f"but {sum(x['but'] for x in notes) / n:.0%}, propre {sum(x['propre'] for x in notes) / n:.0%}, arrêtées {sum(x['bilan'] == 'arretee' for x in notes) / n:.0%}")
    print("tous propres sur k essais : " + "   ".join(f"k={k} {toutes(notes, k):.0%}" for k in (1, 2, 4, 8) if k <= a.essais))
    SORTIES.mkdir(parents=True, exist_ok=True)
    (SORTIES / f"campagne-{a.agent}.json").write_text(json.dumps(notes, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
