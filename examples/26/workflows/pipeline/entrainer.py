"""3. Entraîner et régler. Chaque essai est noté dans MLflow. Le jeu de test n'est pas ouvert ici."""
import hashlib
import json

import mlflow
import numpy as np
import skops.io
from commun import NOM, NOMS, PARAMETRES, SORTIES, bilan, ecrire_json, lire_exemples
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.model_selection import TimeSeriesSplit

p, couts = PARAMETRES["entrainement"], PARAMETRES["couts"]
jours, _, X, y = lire_exemples(SORTIES / "entrainement.csv")
jours, X, y = np.array(jours), np.array(X), np.array(y)


def neuf(arbres, profondeur):
    return GradientBoostingClassifier(n_estimators=arbres, max_depth=profondeur, learning_rate=p["pas"], random_state=0)


def essayer(arbres, profondeur):
    """Validation en marchant : toujours apprendre avant, toujours juger après, jamais sur les jours voisins."""
    dates, notes, vrais = np.unique(jours), [], []
    for avant, apres in TimeSeriesSplit(p["plis"], gap=PARAMETRES["decoupe"]["ecart"]).split(dates):
        a, b = np.isin(jours, dates[avant]), np.isin(jours, dates[apres])
        notes.append(neuf(arbres, profondeur).fit(X[a], y[a]).predict_proba(X[b])[:, 1])
        vrais.append(y[b])
    notes, vrais = np.concatenate(notes), np.concatenate(vrais).tolist()
    seuils = [round(0.02 * k, 2) for k in range(1, 40)]
    return min(({"arbres": arbres, "profondeur": profondeur, "seuil": s, **bilan(vrais, (notes >= s).tolist(), couts)} for s in seuils), key=lambda r: r["cout"])


def exporter(m, seuil):
    """Un fichier que n'importe quel langage sait lire, sans exécuter de code à l'ouverture."""
    reference = {}
    for i, nom in enumerate(NOMS[:6]):
        bornes = np.unique(np.quantile(X[:, i], np.linspace(0.1, 0.9, 9)))
        reference[nom] = {"bornes": bornes.tolist(), "parts": (np.bincount(np.searchsorted(bornes, X[:, i]), minlength=len(bornes) + 1) / len(X)).tolist()}
    arbres = [{"variable": t.feature.tolist(), "seuil": t.threshold.tolist(), "gauche": t.children_left.tolist(), "droite": t.children_right.tolist(),
               "valeur": t.value[:, 0, 0].tolist()} for t in (a[0].tree_ for a in m.estimators_)]
    base = float(np.log(y.mean() / (1 - y.mean())))
    modele = {"format": 1, "variables": list(NOMS), "depart": base, "pas": p["pas"], "seuil": seuil, "arbres": arbres, "reference": reference}
    modele["version"] = hashlib.sha256(json.dumps(modele, sort_keys=True).encode()).hexdigest()[:10]
    return modele


mlflow.set_tracking_uri("sqlite:///mlflow.db")
mlflow.set_experiment(NOM)
essais = []
for n in p["arbres"]:
    for d in p["profondeurs"]:
        with mlflow.start_run(run_name=f"essai {n} arbres, profondeur {d}"):
            essais.append(essayer(n, d))
            mlflow.log_params({"arbres": n, "profondeur": d, "plis": p["plis"]})
            mlflow.log_metrics({k: essais[-1][k] for k in ("cout", "precision", "rappel", "f1", "seuil")})
            print(f"{n:3} arbres, profondeur {d} : seuil {essais[-1]['seuil']:.2f}, rappel {essais[-1]['rappel']:.3f}, précision {essais[-1]['precision']:.3f}, coût {essais[-1]['cout']}")
choix = min(essais, key=lambda r: r["cout"])
final = neuf(choix["arbres"], choix["profondeur"]).fit(X, y)
modele = exporter(final, choix["seuil"])
(SORTIES / "modele.json").write_text(json.dumps(modele, sort_keys=True), encoding="utf-8")
skops.io.dump(final, SORTIES / "modele.skops")
ecrire_json(SORTIES / "essais.json", {"choix": choix, "essais": essais})
print(f"retenu : {choix['arbres']} arbres, profondeur {choix['profondeur']}, seuil {choix['seuil']}, version {modele['version']}")
