"""Les cinq mesures DORA, calculées sur un journal de déploiements."""
import json
import pathlib
from datetime import datetime
from statistics import median

DONNEES = pathlib.Path(__file__).parents[1] / "donnees" / "deploiements.json"


def heures(debut, fin):
    return (datetime.fromisoformat(fin) - datetime.fromisoformat(debut)).total_seconds() / 3600


def mesurer(deploiements, jours):
    echoues = [d for d in deploiements if d.get("retabli")]
    return {
        "délai de livraison (médiane, h)": median(heures(d["commit"], d["deploye"]) for d in deploiements),
        "déploiements par semaine": len(deploiements) / jours * 7,
        "taux d'échec": len(echoues) / len(deploiements),
        "rétablissement (médiane, h)": median(heures(d["deploye"], d["retabli"]) for d in echoues) if echoues else None,
        "taux de reprise": sum(d.get("imprevu", False) for d in deploiements) / len(deploiements),
    }


if __name__ == "__main__":
    donnees = json.loads(DONNEES.read_text())
    for periode in donnees["periodes"]:
        print(periode["nom"])
        for nom, valeur in mesurer(periode["deploiements"], periode["jours"]).items():
            print(f"   {nom:<33}{valeur:.2f}")
