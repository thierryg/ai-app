"""Des dizaines de semaines simulées, avec une panne connue dans chacune. Que vaut le veilleur, et que vaut chaque brique ?

    python3 evaluer.py --essais 6

La même panne tombe à des heures différentes. Des semaines sans panne comptent les fausses alertes.
"""
import argparse
import copy
import json
import math
import pathlib
import random
import statistics
import sys

ICI = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(ICI.parents[1] / "solution/python3"))
import parc  # noqa: E402
from veilleur import Veilleur  # noqa: E402

TOPOLOGIE = json.loads((parc.DONNEES / "topologie.json").read_text(encoding="utf-8"))
SEMAINE, JOUR = parc.SEMAINE, parc.JOUR
CALMES = {
    "calme": {},
    "jour férié": {"trafic": lambda t: 0.3 if 32 <= t // JOUR < 33 else 1.0},          # Le vendredi : personne.
    "promotion": {"trafic": lambda t: 2.0 if 31 <= t // JOUR < 32 else 1.0},           # Le jeudi : deux fois plus de monde.
}


def apprendre():
    """Quatre semaines calmes : un veilleur instruit, et des seuils fixes « moyenne + 3 écarts-types » pour comparer."""
    v, series = Veilleur(TOPOLOGIE), {}
    for f in parc.mesures(0, 4 * SEMAINE):
        v.traiter(json.dumps(f))
        series.setdefault((f["service"], f["mesure"]), []).append(f["v"])
    return v, {cle: statistics.fmean(x) + 3 * statistics.pstdev(x) for cle, x in series.items()}


def jouer(instruit, evenements):
    v = copy.deepcopy(instruit)
    for f in evenements:
        v.traiter(json.dumps(f))
    return v


def premier_en_alerte(v, i):
    """La règle du pouce : « le premier qui crie est le coupable »."""
    return [s for s, _ in sorted(((s, min(noms.values())) for s, noms in i["services"].items()), key=lambda x: x[1])]


def sans_changements(v, i):
    w = copy.copy(v)
    w.changements = []
    return [c["service"] for c in w.causes(i)]


def geste(v, i, coupable, marge):
    w = copy.copy(v)
    w.r = v.r | {"marge": marge}
    cible = w.proposer(i, w.causes(i)).get("cible")
    return "aucun" if cible is None else "bon" if cible == coupable else "MAUVAIS"


METHODES = {"premier en alerte": premier_en_alerte, "sans les changements": sans_changements, "complet": lambda v, i: [c["service"] for c in v.causes(i)]}


def debut_au_hasard(panne, essai):
    de = random.Random(f"{panne}-{essai}")
    return 4 * SEMAINE + de.randrange(0, 6) * JOUR + de.randrange(24) * 3600 + de.randrange(12) * 300


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--essais", type=int, default=6)
    p.add_argument("--json", type=pathlib.Path)
    a = p.parse_args()
    instruit, seuils = apprendre()
    depasse = lambda faits: sum(f["v"] > seuils[f["service"], f["mesure"]] for f in faits if "mesure" in f)

    print("Semaines sans panne          seuil fixe   veilleur   incidents")
    for nom, options in CALMES.items():
        faits = parc.scenario(None, leurres=False, **options)
        v = jouer(instruit, faits)
        print(f"  {nom:26} {depasse(faits):8} {sum(i['alertes'] for i in v.incidents):10} {len(v.incidents):11}")

    resultats = []
    print("\nPanne          vues   délai   alertes → incidents   premier   sans chgt   complet   dans les 3   geste proposé")
    for panne, (coupable, _, _) in parc.PANNES.items():
        lignes = []
        for essai in range(a.essais):
            debut = debut_au_hasard(panne, essai)
            faits = parc.scenario(panne, debut, graine=100 + essai)
            v = jouer(instruit, faits)
            siens = [i for i in v.incidents if debut <= i["debut"] <= debut + 5400 + 1800]
            r = {"panne": panne, "essai": essai, "seuil": depasse(faits), "alertes": sum(i["alertes"] for i in v.incidents), "incidents": len(v.incidents), "vue": bool(siens)}
            if siens:
                i = siens[0]
                r |= {"delai": i["debut"] - debut, "rang": {m: (f(v, i) + [coupable]).index(coupable) + 1 for m, f in METHODES.items()}, "gestes": {m: geste(v, i, coupable, m) for m in (5, 10, 20, 40)}}
                r["geste"] = r["gestes"][TOPOLOGIE["reglages"]["marge"]]
            lignes.append(r)
        resultats += lignes
        vues = [r for r in lignes if r["vue"]]
        premier = lambda m: f"{sum(r['rang'][m] == 1 for r in vues)}/{len(vues)}"
        print(f"{panne:14} {len(vues)}/{a.essais}  {statistics.median(r['delai'] for r in vues) / 60 if vues else math.nan:4.0f} min  {statistics.median(r['alertes'] for r in lignes):7.0f} → {statistics.median(r['incidents'] for r in lignes):<9.0f}"
              f"  {premier('premier en alerte'):>7}   {premier('sans les changements'):>9}   {premier('complet'):>7}   {sum(r['rang']['complet'] <= 3 for r in vues)}/{len(vues):<10}  "
              + ", ".join(f"{n} {g}" for g in ("bon", "MAUVAIS", "aucun") if (n := sum(r["geste"] == g for r in vues))))
    vues = [r for r in resultats if r["vue"]]
    print("\nMarge exigée entre les deux premières causes")
    for marge in (5, 10, 20, 40):
        gestes = [r["gestes"][marge] for r in vues]
        print(f"  {marge:3} points   " + "   ".join(f"{g} {gestes.count(g)}" for g in ("bon", "MAUVAIS", "aucun")))
    print(f"\n{len(vues)} pannes vues sur {len(resultats)}. Bonne cause en premier : " + ", ".join(f"{m} {sum(r['rang'][m] == 1 for r in vues) / len(resultats):.0%}" for m in METHODES))
    if a.json:
        a.json.write_text(json.dumps(resultats), encoding="utf-8")


if __name__ == "__main__":
    main()
