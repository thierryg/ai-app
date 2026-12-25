"""Dessine note et coût de plusieurs versions, un cadre par espace. Demande matplotlib (image « mlops »).

    python3 figure.py sortie.png "Titre=dossier-evaluations" "Titre=…"
"""
import json
import pathlib
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402


def main():
    cadres = [a.rsplit("=", 1) for a in sys.argv[2:]]
    f, axes = plt.subplots(1, len(cadres), figsize=(5.2 * len(cadres), 3.8), sharey=True, sharex=True, squeeze=False)
    for a, (titre, dossier) in zip(axes[0], cadres):
        noms = json.loads(pathlib.Path(dossier, "noms.json").read_text(encoding="utf-8"))    # version → légende, la première sert de repère
        for i, (v, nom) in enumerate(noms.items()):
            e = json.loads(pathlib.Path(dossier, f"{v}.json").read_text(encoding="utf-8"))
            x, y = e["jetons"] / e["cas"], e["justes"]
            a.scatter(x, y, s=80, color="#898781" if i == 0 else "#257de0", edgecolor="white", linewidth=1.5, zorder=3)
            a.annotate(f"{nom}\n{y} justes", (x, y), xytext=(0, -9), textcoords="offset points", ha="center", va="top", fontsize=9, color="#333333")
        a.set_title(titre, loc="left", fontsize=11, fontweight="bold", color="#333333")
        a.set_xlabel("jetons par question", color="#898781")
        a.spines[["top", "right"]].set_visible(False)
        a.spines[["left", "bottom"]].set_color("#cccccc")
        a.tick_params(colors="#898781", labelleft=True)
        a.grid(axis="y", color="#eeeeee")
        a.set_axisbelow(True)
        a.set_ylim(0, 32)
        a.set_xlim(150, 750)
    axes[0][0].set_ylabel("réponses justes sur 32", color="#898781")
    f.tight_layout()
    f.savefig(sys.argv[1], dpi=170)


if __name__ == "__main__":
    main()
