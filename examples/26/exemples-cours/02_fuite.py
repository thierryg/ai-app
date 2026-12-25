"""Le même algorithme, jugé de quatre façons. Trois mentent."""
import chemins  # noqa: F401
import numpy as np
from commun import exemples
from parc import parc
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import average_precision_score

lignes = parc(293, 80)
tout = list(exemples(lignes))
jours, X, y = np.array([x[0] for x in tout]), np.array([x[3:9] for x in tout]), np.array([x[-1] for x in tout])
futur = {}
for jour, disque, _, _, utilise, _ in lignes:
    futur[disque, jour] = utilise
# Une « moyenne lissée » centrée sur le jour : elle contient les trois jours suivants.
lissee = np.array([np.mean([futur[x[1], x[0] + k] for k in range(-3, 4)]) for x in tout])


def noter(a, b, donnees):
    m = RandomForestClassifier(100, random_state=0, n_jobs=2).fit(donnees[a], y[a])
    return average_precision_score(y[b], m.predict_proba(donnees[b])[:, 1])


hasard = np.random.default_rng(0).random(len(y)) < 0.8
avant, apres = jours < 223, jours >= 230
print("précision moyenne, de 0 à 1")
print(f"  tirage au hasard des lignes          {noter(hasard, ~hasard, X):.3f}   les jours voisins sont des deux côtés")
print(f"  hasard, et la moyenne lissée         {noter(hasard, ~hasard, np.column_stack([X, lissee])):.3f}   les deux fautes")
print(f"  le passé puis le futur, mais lissée  {noter(avant, apres, np.column_stack([X, lissee])):.3f}   la variable connaît demain")
print(f"  le passé, un trou, puis le futur     {noter(avant, apres, X):.3f}   ce que vous aurez vraiment")
