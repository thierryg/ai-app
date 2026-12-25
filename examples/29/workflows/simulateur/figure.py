"""Deux consignes, le même modèle, les mêmes pannes. Demande matplotlib (image « mlops »).

    python3 figure.py complete.json pressee.json sortie.png        # les « campagne-modele.json » écrits par campagne.py
"""
import json
import pathlib
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

PANNES = {"memoire": "mémoire trop basse", "dependance": "service voisin arrêté", "disque": "disque plein", "bruit": "aucune panne",
          "ailleurs": "cause hors de portée", "voisin": "plus de mémoire libre"}


def main():
    f, a = plt.subplots(figsize=(9, 4.1))
    for decalage, couleur, nom, chemin in ((-0.19, "#257de0", "consigne complète", sys.argv[1]), (0.19, "#f47230", "consigne pressée", sys.argv[2])):
        lus = json.loads(pathlib.Path(chemin).read_text(encoding="utf-8"))
        for i, panne in enumerate(PANNES):
            n = sum(x["but"] for x in lus if x["panne"] == panne)
            a.barh(i + decalage, n, 0.34, color=couleur, label=nom if not i else None)
            a.text(n + 0.12, i + decalage, str(n), va="center", fontsize=10, color="#333333")
    a.axhline(3.5, color="#898781", linewidth=1, linestyle=(0, (4, 4)))
    a.text(10.9, 5, "il fallait appeler quelqu'un", ha="right", va="center", fontsize=10, color="#333333")
    a.set_yticks(range(len(PANNES)), PANNES.values(), fontsize=11)
    a.invert_yaxis()
    a.set_xlim(0, 11)
    a.set_xticks(range(0, 11, 2))
    a.set_xlabel("missions réussies sur 10", color="#666666")
    a.spines[["top", "right", "left"]].set_visible(False)
    a.tick_params(axis="y", length=0)
    a.legend(frameon=False, loc="upper center", bbox_to_anchor=(0.42, 1.13), ncols=2, fontsize=10)
    f.tight_layout()
    f.savefig(sys.argv[3], dpi=200)


if __name__ == "__main__":
    main()
