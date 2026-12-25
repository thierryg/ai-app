"""Dix disques, et toutes les mesures refaites à la main."""
notes = [0.95, 0.90, 0.80, 0.60, 0.55, 0.40, 0.30, 0.20, 0.10, 0.05]
vrais = [1, 1, 0, 1, 0, 0, 1, 0, 0, 0]
MANQUE, FAUSSE = 240, 15

print("seuil  alertes  précision  rappel   F1    coût (min)")
for seuil in (0.85, 0.50, 0.25, 0.08):
    alertes = [n >= seuil for n in notes]
    vp = sum(a and v for a, v in zip(alertes, vrais))
    fp, fn = sum(alertes) - vp, sum(vrais) - vp
    print(f"{seuil:5.2f}{sum(alertes):8}{vp / (vp + fp):11.2f}{vp / (vp + fn):8.2f}{2 * vp / (2 * vp + fp + fn):6.2f}{fn * MANQUE + fp * FAUSSE:10}")

# L'AUC : je tire un disque qui a saturé et un qui n'a pas saturé. Quelle chance que le premier ait la meilleure note ?
paires = [(a, b) for a, v in zip(notes, vrais) if v for b, w in zip(notes, vrais) if not w]
gagnees = sum(a > b for a, b in paires)
print(f"\nAUC : {gagnees} paires bien rangées sur {len(paires)} = {gagnees / len(paires):.2f}")

# Pour un nombre, par exemple « combien de jours avant 90 % ? », on mesure une distance.
reel, prevu = [3, 5, 4, 6, 30], [4, 5, 3, 7, 12]
ecarts = [abs(a - b) for a, b in zip(reel, prevu)]
print(f"erreur absolue moyenne {sum(ecarts) / 5:.1f} jours, RMSE {(sum(e * e for e in ecarts) / 5) ** 0.5:.1f} jours : une seule grosse erreur suffit")
