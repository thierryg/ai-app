"""4. Évaluer CE QUE L'ON LIVRE : le fichier JSON lu par le service, pas l'objet Python de l'entraînement."""
import skops.io
from commun import NOMS, PARAMETRES, SORTIES, bilan, ecrire_json, lire_exemples
from prevoir import SEUIL, charger, probabilite
from sklearn.metrics import roc_auc_score

couts, barriere = PARAMETRES["couts"], PARAMETRES["barriere"]
_, roles, X, y = lire_exemples(SORTIES / "test.csv")
modele = charger(SORTIES / "modele.json")
notes = [probabilite(modele, x) for x in X]
chemin = SORTIES / "modele.skops"
# skops refuse ce type par défaut : un arbre piégé lirait hors de la mémoire. Nous venons d'écrire ce fichier nous-mêmes.
origine = skops.io.load(chemin, trusted=["sklearn.tree._tree.Tree"]).predict_proba(X)[:, 1]
ecart = max(abs(a - b) for a, b in zip(notes, origine))

alertes = [n >= modele["seuil"] for n in notes]
regle = [x[NOMS.index("projection")] >= SEUIL for x in X]
mesures = {"version": modele["version"], "auc": round(float(roc_auc_score(y, notes)), 4), "ecart_export": float(f"{ecart:.1e}"),
           "modele": bilan(y, alertes, couts), "regle": bilan(y, regle, couts),
           "roles": {r: bilan([v for v, q in zip(y, roles) if q == r], [a for a, q in zip(alertes, roles) if q == r], couts) for r in sorted(set(roles))}}
m = mesures["modele"]
fautes = [f"{nom} {m[nom]:.2f} sous {barriere[nom]:.2f}" for nom in ("rappel", "precision") if m[nom] < barriere[nom]]
# Un rôle qui ne sature presque jamais ne se juge pas : dix cas au moins.
fautes += [f"rôle {r} : rappel {b['rappel']:.2f} sous {barriere['rappel_role']:.2f}" for r, b in mesures["roles"].items()
           if b["saturations"] >= 10 and b["rappel"] < barriere["rappel_role"]]
if m["cout"] >= mesures["regle"]["cout"]:
    fautes.append("ne fait pas mieux que la règle de trois")
if ecart > 1e-9:
    fautes.append(f"le modèle exporté ne répond pas comme l'original (écart {ecart:.1e})")
mesures["fautes"], mesures["verdict"] = fautes, "refusé" if fautes else "accepté"
ecrire_json(SORTIES / "mesures.json", mesures)
for nom in ("modele", "regle"):
    b = mesures[nom]
    print(f"{nom:7} rappel {b['rappel']:.3f}  précision {b['precision']:.3f}  F1 {b['f1']:.3f}  coût {b['cout']}")
for r, b in mesures["roles"].items():
    print(f"   {r:12} {b['saturations']:4} saturations, rappel {b['rappel']:.2f}, précision {b['precision']:.2f}")
print(f"AUC {mesures['auc']}, écart à l'export {ecart:.1e}, verdict : {mesures['verdict']}", *fautes, sep="\n   ")
