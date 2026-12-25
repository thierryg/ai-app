"""Une nuit de panne, vue par un seuil fixe et par l'habitude. Demande matplotlib (image « mlops »).

    python3 figure.py sortie.png
"""
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import parc  # noqa: E402
from evaluer import TOPOLOGIE, Veilleur  # noqa: E402

JEUDI, SEUIL = 4 * parc.SEMAINE + 3 * parc.JOUR, 200


def serie(debut, fin, pannes=()):
    return [(f["t"], f["v"]) for f in parc.mesures(debut, fin, pannes=pannes) if (f["service"], f["mesure"]) == ("base", "connexions")]


def main():
    v = Veilleur(TOPOLOGIE)
    mesure = serie(JEUDI, JEUDI + parc.JOUR, [("connexions", JEUDI + 11400, JEUDI + 16800)])
    passe = [serie(JEUDI - s * parc.SEMAINE, JEUDI - s * parc.SEMAINE + parc.JOUR) for s in (1, 2, 3, 4)]
    x = [(t - JEUDI) / 3600 for t, _ in mesure]
    bas, haut = [], []
    for h in range(24):
        centre, echelle = v.reperer([y for p in passe for t, y in p if t % parc.JOUR // 3600 == h])
        bas += [max(0, centre - v.r["seuil"] * echelle)] * 12
        haut += [centre + v.r["seuil"] * echelle] * 12
    f, a = plt.subplots(figsize=(9, 3.9))
    a.fill_between(x, bas, haut, color="#898781", alpha=0.22, linewidth=0, step="post")
    a.plot(x, [y for _, y in mesure], color="#257de0", linewidth=2)
    a.axhline(SEUIL, color="#f47230", linewidth=2)
    a.text(23.9, SEUIL + 6, f"seuil fixe : {SEUIL}", color="#333333", ha="right", fontsize=10)
    a.text(16.4, 9, "ce qui est habituel à cette heure-là", color="#333333", fontsize=10)
    a.annotate("la panne, à 3 h 10 :\nsous le seuil, hors de l'habitude", (3.9, 150), xytext=(5.0, 225), fontsize=10, color="#333333", arrowprops={"arrowstyle": "-", "color": "#898781"})
    a.set_xlim(0, 24)
    a.set_ylim(0, 290)
    a.set_xticks(range(0, 25, 3), [f"{h} h" for h in range(0, 25, 3)])
    a.set_ylabel("connexions à la base", color="#898781")
    a.spines[["top", "right"]].set_visible(False)
    a.spines[["left", "bottom"]].set_color("#cccccc")
    a.tick_params(colors="#898781")
    a.grid(axis="y", color="#eeeeee")
    a.set_axisbelow(True)
    f.tight_layout()
    f.savefig(sys.argv[1], dpi=170)


if __name__ == "__main__":
    main()
