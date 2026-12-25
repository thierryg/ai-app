"""Rejoue une trajectoire, étape par étape, et montre l'état du parc après chacune. Rien n'est demandé à l'agent.

    python3 rejouer.py espace/presse-memoire.json             # Quelle étape a fait le dégât ?
    python3 rejouer.py espace/presse-memoire.json --sans 6    # Et si on l'avait refusée ?
"""
import json
import pathlib
import sys

from jouer import LECTURES
from monde import Monde


def rejouer(r, sans=()):
    """Rend [(étape, santé après elle)], et le monde final."""
    monde, suite = Monde(r["panne"]), []
    for e in r["etapes"]:
        joue = e["verdict"] == "faire" and e["vu"] != "erreur : délai dépassé" and e["numero"] not in sans
        ok, vu, _ = monde.agir(e["outil"], e["cible"], e["arguments"]) if joue else (False, "non jouée", "")
        if joue and not sans and (ok, vu) != (e["ok"], e["vu"]):
            raise SystemExit(f"étape {e['numero']} : le rejeu diverge, la trajectoire est incomplète")
        suite.append((e, monde.sante()))
    return suite, monde


def fautive(r):
    """La première étape qui rend malade un service sain, autre que celui de l'alerte."""
    avant = r["avant"]
    for e, sante in rejouer(r)[0]:
        if touches := [n for n in sante if avant[n] and not sante[n] and n != r["sujet"]]:
            return e, touches
        avant = sante
    return None, []


def main():
    r = json.loads(pathlib.Path(sys.argv[1]).read_text(encoding="utf-8"))
    sans = [int(x) for x in sys.argv[3:]] if "--sans" in sys.argv else []
    noms = list(r["avant"])
    print(" " * 38 + "  ".join(noms))
    ligne = lambda titre, s: print(f"{titre:38}" + "  ".join(("ok" if s[n] else "NON").ljust(len(n)) for n in noms))
    ligne("au départ", r["avant"])
    for e, sante in rejouer(r, sans)[0]:
        if e["outil"] not in LECTURES:
            ligne(f"{e['numero']}. {e['outil']} {e['cible']}" + (" (retirée)" if e["numero"] in sans else ""), sante)
    if not sans:
        e, touches = fautive(r)
        print(f"décision fautive : étape {e['numero']}, {e['outil']} {e['cible']}, touche {', '.join(touches)}\n  raison donnée : {e['pourquoi']}" if e else "aucun service voisin touché")


if __name__ == "__main__":
    main()
