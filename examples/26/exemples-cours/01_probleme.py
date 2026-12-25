"""Avant tout modèle : quelle question, quelle erreur coûte quoi, et que vaut une règle toute bête ?"""
import chemins  # noqa: F401
from commun import PARAMETRES, bilan, exemples
from parc import parc
from prevoir import NOMS

tout = [x for x in exemples(parc(293)) if x[0] >= 230]
y = [x[-1] for x in tout]
utilise, projection = 3 + NOMS.index("utilise"), 3 + NOMS.index("projection")
regles = {"ne jamais alerter": [False] * len(tout), "alerter à 85 %": [x[utilise] >= 85 for x in tout],
          "alerter à 75 %": [x[utilise] >= 75 for x in tout], "règle de trois": [x[projection] >= 90 for x in tout]}
print(f"{len(tout)} jours de disque, {sum(y)} suivis d'une saturation dans les 7 jours\n")
print(f"{'':18}{'justes':>8}{'rappel':>8}{'précision':>11}{'coût (h)':>10}")
for nom, alertes in regles.items():
    b = bilan(y, alertes, PARAMETRES["couts"])
    justes = sum(a == bool(v) for a, v in zip(alertes, y)) / len(y)
    print(f"{nom:18}{justes:8.1%}{b['rappel']:8.2f}{b['precision']:11.2f}{b['cout'] / 60:10.0f}")
