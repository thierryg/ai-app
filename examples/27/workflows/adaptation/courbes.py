"""Dessine deux figures à partir des essais : validation facile contre validation neuve, et métier contre culture générale.

    python3 courbes.py essai-pour-les-courbes sortie.png
"""
import json
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from commun import SORTIES  # noqa: E402

BLEU, ORANGE, GRIS, ENCRE = "#257de0", "#f47230", "#898781", "#333333"


def style(a, titre, x):
    a.set_title(titre, loc="left", fontsize=11, color=ENCRE, fontweight="bold")
    a.set_xlabel(x, color=GRIS)
    a.spines[["top", "right"]].set_visible(False)
    a.spines[["left", "bottom"]].set_color("#cccccc")
    a.tick_params(colors=GRIS)
    a.grid(axis="y", color="#eeeeee")
    a.set_axisbelow(True)


def main():
    c = json.loads((SORTIES / sys.argv[1] / "courbe.json").read_text())
    f, (g, d) = plt.subplots(1, 2, figsize=(10.4, 4), gridspec_kw={"wspace": 0.28})
    for nom, couleur, texte in (("facile", GRIS, "tournures déjà vues"), ("neuve", BLEU, "tournures neuves")):
        x, y = zip(*c[nom])
        g.plot(x, y, color=couleur, linewidth=2, marker="o", markersize=5)
        g.annotate(texte, (x[-1], y[-1]), xytext=(0, 9), textcoords="offset points", ha="right", color=couleur, fontsize=10)
    g.set_ylim(0)
    style(g, "Deux validations du même entraînement\nperte, plus bas est mieux", "lots vus")
    points = []
    for dossier in sorted(SORTIES.glob("*/validation.json")):
        n = json.loads(dossier.read_text())
        essai = dossier.parent.name
        if essai.startswith(("rejeu", "seul", "grand", "origine")):
            points.append((n["exactes"], n["culture"], not essai.startswith("seul"), essai))
    for x, y, bon, essai in points:
        d.scatter(x, y, s=70, color=GRIS if essai == "origine" else BLEU if bon else ORANGE, edgecolor="white", linewidth=1.5, zorder=3)
    d.set_xlim(-0.03, 1.03)
    d.set_ylim(0, 1)
    pour = matplotlib.ticker.PercentFormatter(1)
    d.xaxis.set_major_formatter(pour)
    d.yaxis.set_major_formatter(pour)
    style(d, "Ce qu'il apprend, ce qu'il oublie\nculture générale, chaque point est un essai", "fiches exactes, tournures neuves")
    d.legend(handles=[plt.Line2D([], [], marker="o", linestyle="", color=k, label=v) for k, v in ((GRIS, "modèle d'origine"), (ORANGE, "métier seul"), (BLEU, "métier et rejeu"))], frameon=False, loc="lower left", fontsize=9)
    f.savefig(sys.argv[2], dpi=170, bbox_inches="tight")


if __name__ == "__main__":
    main()
