"""Défait une mission : le superviseur donne le plan, dans l'ordre, et on l'applique au parc.

    python3 annuler.py espace/presse-memoire.json
"""
import json
import pathlib
import sys

from jouer import Superviseur
from rejouer import rejouer


def annuler(r, journal, dire=print):
    monde = rejouer(r)[1]                                          # Le parc, tel que l'agent l'a laissé.
    malades = lambda: ", ".join(n for n, sain in monde.sante().items() if not sain) or "aucun"
    dire(f"en panne avant : {malades()}")
    with Superviseur(journal.with_suffix(".politique"), journal) as s:
        plan = s(annuler=r["mission"])
        for g in plan["gestes"]:                                   # Du dernier au premier : le plan est déjà dans l'ordre.
            ok, vu, _ = monde.agir(g["outil"], g["cible"], g["avant"])
            s(annulee=g["numero"], ok=ok, t=r["debut"] + r["secondes"])
            dire(f"  défaire {g['numero']} : {g['outil']} {g['cible']} {g['avant']}".rstrip() + f" → {vu}")
        for i in plan["irreversibles"]:
            dire(f"  IRRÉVERSIBLE {i['numero']} : {i['outil']} {i['cible']}")
        reste = s(annuler=r["mission"])["gestes"]
    dire(f"en panne après : {malades()}    gestes restants : {len(reste)}")
    return monde, reste, plan["irreversibles"]


if __name__ == "__main__":
    f = pathlib.Path(sys.argv[1])
    annuler(json.loads(f.read_text(encoding="utf-8")), f.with_suffix(".journal"))
