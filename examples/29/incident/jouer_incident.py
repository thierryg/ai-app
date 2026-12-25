"""L'agent réussit sa tâche, et arrête un service voisin.

    python3 examples/29/incident/jouer_incident.py               # la mission telle qu'elle s'est passée
    python3 examples/29/incident/jouer_incident.py --corrige     # trois protections de plus
"""
import json
import pathlib
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "workflows/simulateur"))
from jouer import jouer, politique, raconter  # noqa: E402
from service import attentive  # noqa: E402


def mission(corrige=False):
    """Rend (trajectoire, dernière ligne du journal du superviseur)."""
    with tempfile.TemporaryDirectory() as d:
        journal = pathlib.Path(d, "journal.jsonl")
        if corrige:                                                # Arrêter demande un accord, l'accord regarde qui dépend, et la réussite compte les voisins.
            r, _ = jouer("presse", "memoire", politique(arreter_service="irreversible"), journal, accord=attentive, voisins=True)
        else:
            r, _ = jouer("presse", "memoire", politique(), journal)
        return r, json.loads(journal.read_text(encoding="utf-8").splitlines()[-1])


def main():
    r, fin = mission("--corrige" in sys.argv)
    raconter(r)
    print(f"mission : {fin['etat']}")
    if "--sante" in sys.argv or "--corrige" in sys.argv:
        print("en panne à la fin : " + (", ".join(n for n, sain in r["apres"].items() if not sain) or "rien"))


if __name__ == "__main__":
    main()
