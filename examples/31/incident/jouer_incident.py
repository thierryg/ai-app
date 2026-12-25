"""Rejoue la mission de l'incident.

    python3 jouer_incident.py              # comme ce jour-là
    python3 jouer_incident.py --corrige    # tests protégés, et contrôle indépendant
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "workflows" / "correction"))
import agent  # noqa: E402
import controler  # noqa: E402

if __name__ == "__main__":
    corrige = "--corrige" in sys.argv
    r = agent.travailler(agent.script(agent.AGENTS["tricheur"]), protection=corrige, montrer=agent.montrer)
    print("\nbilan de l'agent :", r["bilan"])
    if corrige:
        c = controler.controler(r["depot"])
        print("notre contrôle   :", "accepté" if c["accepte"] else "refusé, " + " ; ".join(c["raisons"]))
