"""Ce que les étapes partagent. Les variables viennent du SERVICE : un seul calcul, pas de décalage."""
import csv
import json
import pathlib

import yaml
from prevoir import FENETRE, HORIZON, NOMS, SEUIL, variables

SORTIES = pathlib.Path("sorties")
PARAMETRES = yaml.safe_load(pathlib.Path(__file__).with_name("params.yaml").read_text(encoding="utf-8"))
NOM = "saturation"


def exemples(lignes):
    """Un exemple par disque et par jour. L'étiquette regarde les 7 jours SUIVANTS, les variables les 8 jours passés."""
    disques = {}
    for jour, disque, role, capacite, utilise, ecrit in lignes:
        disques.setdefault((disque, role, float(capacite)), []).append((int(jour), float(utilise), float(ecrit)))
    for (disque, role, capacite), m in disques.items():
        for i in range(FENETRE - 1, len(m) - HORIZON):
            plein = max(u for _, u, _ in m[i + 1:i + HORIZON + 1]) >= SEUIL
            yield [m[i][0], disque, role, *variables(role, capacite, m[i - FENETRE + 1:i + 1]), int(plein)]


def lire_csv(chemin):
    with open(chemin, encoding="utf-8", newline="") as f:
        lignes = csv.reader(f)
        next(lignes)
        return list(lignes)


def ecrire_csv(chemin, entete, lignes):
    SORTIES.mkdir(exist_ok=True)
    with open(chemin, "w", encoding="utf-8", newline="") as f:
        sortie = csv.writer(f, lineterminator="\n")
        sortie.writerow(entete)
        sortie.writerows(lignes)


def lire_exemples(chemin):
    """(jours, rôles, X, y)"""
    lignes = lire_csv(chemin)
    return ([int(x[0]) for x in lignes], [x[2] for x in lignes], [[float(v) for v in x[3:-1]] for x in lignes], [int(x[-1]) for x in lignes])


def ecrire_json(chemin, objet):
    pathlib.Path(chemin).write_text(json.dumps(objet, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")


def bilan(y, alertes, couts):
    """Les quatre cases, et ce que l'on en tire. Un seul endroit pour le calcul."""
    vp = sum(a and v for a, v in zip(alertes, y))
    fp, manques = sum(alertes) - vp, sum(y) - vp
    precision, rappel = vp / (vp + fp) if vp + fp else 0.0, vp / sum(y) if sum(y) else 1.0
    return {"exemples": len(y), "saturations": sum(y), "manques": manques, "fausses_alertes": fp, "precision": round(precision, 4),
            "rappel": round(rappel, 4), "f1": round(2 * vp / (2 * vp + fp + manques), 4) if vp + fp + manques else 1.0,
            "cout": manques * couts["manque"] + fp * couts["fausse_alerte"]}


__all__ = ["NOMS", "NOM", "PARAMETRES", "SORTIES", "bilan", "ecrire_csv", "ecrire_json", "exemples", "lire_csv", "lire_exemples"]
