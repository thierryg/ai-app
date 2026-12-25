"""Attendre plusieurs relevés de suite : moins de fausses alertes, mais on voit plus tard."""
import random

de = random.Random(30)
UN_MOIS = [de.random() < 0.01 for _ in range(30 * 288)]            # Un relevé sur cent est faux, sans raison : réseau, horloge, hasard.

for suite in (1, 2, 3, 4):
    alertes = sum(all(UN_MOIS[i - suite + 1:i + 1]) for i in range(suite - 1, len(UN_MOIS)))
    print(f"{suite} de suite : {alertes:3} fausses alertes par mois et par mesure, {alertes * 25:5} pour 25 mesures, panne vue après {suite * 5 - 5:2} à {suite * 5} minutes")
