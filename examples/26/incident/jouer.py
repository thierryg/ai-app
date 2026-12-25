"""Rejoue l'incident : la validation, puis la vraie vie. Avec --corrige, la version réparée."""
import sys

import numpy as np
from entrainement import NOMS, niveaux, pic, tableau
from parc import parc
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.metrics import average_precision_score, precision_score, recall_score

corrige = "--corrige" in sys.argv
lignes = parc(330)
tout = list(tableau(lignes, corrige))
jours, X, y = np.array([t[0] for t in tout]), np.array([t[2] for t in tout]), np.array([t[3] for t in tout])
modele = GradientBoostingClassifier(n_estimators=60, random_state=0).fit(X[jours < 223], y[jours < 223])


def dire(titre, garde, donnees):
    notes = modele.predict_proba(donnees)[:, 1]
    a = notes >= 0.3
    print(f"{titre:32} précision moyenne {average_precision_score(y[garde], notes):.2f}   rappel {recall_score(y[garde], a):.2f}   précision {precision_score(y[garde], a):.2f}")
    return notes


validation = (jours >= 230) & (jours < 286)
production = jours >= 293
dire("validation, jours 230 à 285", validation, X[validation])


def servie(jour, disque, x):
    """Le jour même, le service ne connaît que les mesures déjà arrivées."""
    if corrige:
        return x
    niveau = {(disque, j): niveau_reel[disque, j] for j in range(jour - 7, jour + 1)}
    return [*x[:3], pic(niveau, disque, jour)]


niveau_reel = niveaux(lignes)
envoyees = np.array([servie(*t[:3]) for t in tout if t[0] >= 293])
dire("production, à partir du jour 293", production, envoyees)

print("\nvariables notées par le service, et recalculées une semaine plus tard par le programme d'entraînement")
recalculees = X[production]
choisi = int(np.argmax(np.abs(envoyees - recalculees).sum(axis=1) * (y[production] == 1)))
print(f"{'':14}{'servie':>9}{'recalculée':>12}{'lignes différentes':>21}")
for i, nom in enumerate(NOMS):
    print(f"{nom:14}{envoyees[choisi, i]:9.2f}{recalculees[choisi, i]:12.2f}{np.mean(np.abs(envoyees[:, i] - recalculees[:, i]) > 1e-9):20.0%}")
print("poids dans le modèle : " + ", ".join(f"{n} {p:.2f}" for n, p in zip(NOMS, modele.feature_importances_)))
