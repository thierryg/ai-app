"""Une mission réelle, rejouée tour par tour : ce que l'agent a décidé, et ce que le monde a répondu."""
import json
import pathlib
import sys

RELEVE = pathlib.Path(__file__).resolve().parent.parent / "donnees/releve.jsonl"

if __name__ == "__main__":
    tache, mode = sys.argv[1] if len(sys.argv) > 1 else "disque", sys.argv[2] if len(sys.argv) > 2 else "react"
    mission = next(m for m in map(json.loads, open(RELEVE, encoding="utf-8")) if (m["tache"], m["mode"]) == (tache, mode))
    for n, etape in enumerate(mission["plan"], 1):
        print(f"plan {n}. {etape}")
    for l in mission["journal"]:
        detail = f"{l['outil']}({l['arguments'].get('service', '')})" if "outil" in l else l.get("raison", "")
        print(f"tour {l['tour']:>2}  {l['etat']:<10} {detail:<34} {l.get('statut', '')}")
    print(f"\n{mission['etat']} : {mission['reponse']}\n{mission['tours']} tours, {mission['jetons']} jetons, {mission['secondes']} s")
