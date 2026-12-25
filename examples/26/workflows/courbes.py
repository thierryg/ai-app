"""La figure du cours : deux mondes qui changent au jour 300, le même modèle, deux mesures.

    python3 examples/26/workflows/courbes.py docs/chapters/26/images/courbes.png      (dans l'image « mlops »)
"""
import bisect
import pathlib
import sys

CHAPITRE = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(CHAPITRE / d) for d in ("donnees", "solution/python3", "workflows/pipeline")]
import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from commun import exemples  # noqa: E402
from parc import parc  # noqa: E402
from prevoir import NOMS, charger, probabilite, psi  # noqa: E402

modele = charger(CHAPITRE / "donnees/modele.json")
ref = modele["reference"]
jours = list(range(244, 412, 14))
resultats = {}
for monde in ("sans_purge", "vidange"):
    tout = list(exemples(parc(430, 200, 26, monde, 300)))
    ecarts, manques = [], []
    for debut in jours:
        lot = [x for x in tout if debut <= x[0] < debut + 14]
        pires = []
        for i, nom in enumerate(NOMS[:6]):
            compte = [0] * len(ref[nom]["parts"])
            for x in lot:
                compte[bisect.bisect_left(ref[nom]["bornes"], x[3 + i])] += 1
            pires.append(psi(ref[nom]["parts"], compte))
        ecarts.append(max(pires))
        manques.append(sum(x[-1] and probabilite(modele, x[3:-1]) < modele["seuil"] for x in lot))
    resultats[monde] = (ecarts, manques)
    print(monde, [round(e, 2) for e in ecarts], manques)

ENCRE, GRIS = "#33322e", "#898781"
plt.rcParams.update({"font.size": 10, "font.family": "DejaVu Sans", "text.color": ENCRE, "axes.labelcolor": ENCRE, "xtick.color": ENCRE, "ytick.color": ENCRE})
figure, axes = plt.subplots(1, 2, figsize=(10, 4), dpi=200)
for axe, k, titre in ((axes[0], 0, "Les entrées ont-elles bougé ?\nPSI le plus haut"), (axes[1], 1, "Le modèle a-t-il tort ?\nsaturations manquées, par période de 14 jours")):
    for monde, couleur, nom, hauteur in (("sans_purge", "#257de0", "la purge des journaux a disparu", (0.33, 222)[k]), ("vidange", "#f47230", "une équipe vide les disques dès 78 %", (2.2, 10)[k])):
        y = resultats[monde][k]
        axe.plot([j + 7 for j in jours], y, color=couleur, linewidth=2, marker="o", markersize=5)
        axe.text(jours[-1] + 7, hauteur, nom, ha="right", va="bottom")
    axe.axvline(300, color=GRIS, linewidth=1, linestyle=":")
    axe.text(298, 0.62, "le monde\nchange", transform=axe.get_xaxis_transform(), ha="right", color=GRIS)
    axe.set_title(titre, loc="left", fontsize=10, fontweight="bold")
    axe.set_xlabel("jour")
    axe.set_ylim(0, max(max(r[k]) for r in resultats.values()) * 1.25)
    axe.grid(axis="y", color="#e6e5e1", linewidth=0.8)
    axe.spines[["top", "right", "left"]].set_visible(False)
axes[0].axhline(0.25, color=GRIS, linewidth=1)
axes[0].text(246, 0.3, "alerte à 0,25", color=GRIS, va="bottom")
figure.tight_layout(w_pad=3)
figure.savefig(sys.argv[1])
