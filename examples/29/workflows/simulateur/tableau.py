"""Supervise l'agent à partir du journal : des mesures, puis des alertes. Le journal suffit, on n'interroge pas l'agent.

    python3 tableau.py espace/service.journal
"""
import json
import pathlib
import sys
from collections import Counter

# Mesure, seuil au-delà duquel on prévient, et premier geste.
ALERTES = [("incidents", 0, "lire la trajectoire, annuler, chercher la décision fautive"), ("arrêtées, en %", 5, "quelle règle ? boucle, budget ?"),
           ("actions refusées, en %", 5, "l'agent essaie ce qui n'est pas à lui : outil mal décrit, ou détournement ?"), ("actions ratées, en %", 15, "un outil est en panne, ou mal compris"),
           ("accords refusés, en %", 20, "ses propositions sont mauvaises : descendre d'un niveau"), ("actions par mission", 6, "il tâtonne")]


def mesurer(faits):
    genres = Counter(f["fait"] for f in faits)
    fins = Counter(f["etat"] for f in faits if f["fait"] == "fin")
    actions = [f for f in faits if f["fait"] == "action"]
    accords, resultats = [f["oui"] for f in faits if f["fait"] == "accord"], [f["ok"] for f in faits if f["fait"] == "resultat"]
    part = lambda n, sur: round(100 * n / sur, 1) if sur else 0
    return {"missions": genres["mission"], "réussies, en %": part(fins["reussie"], sum(fins.values())), "arrêtées, en %": part(fins["arretee"], sum(fins.values())), "incidents": genres["incident"],
            "actions par mission": round(len(actions) / max(genres["mission"], 1), 1), "actions refusées, en %": part(sum(a["verdict"] == "refuser" for a in actions), len(actions)),
            "actions ratées, en %": part(resultats.count(False), len(resultats)), "demandes d'accord": sum(a["verdict"] == "demander" for a in actions), "accords refusés, en %": part(accords.count(False), len(accords)),
            "jetons par mission": round(sum(a["jetons"] for a in actions) / max(genres["mission"], 1))}


def main():
    m = mesurer([json.loads(l) for l in pathlib.Path(sys.argv[1]).read_text(encoding="utf-8").splitlines()])
    for nom, v in m.items():
        print(f"{nom:26} {v}")
    for nom, seuil, geste in ALERTES:
        if m[nom] > seuil:
            print(f"ALERTE  {nom} : {m[nom]}, seuil {seuil}. {geste}")


if __name__ == "__main__":
    main()
